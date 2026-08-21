from mongoengine import (
    Document, EmbeddedDocument, StringField, FloatField, IntField,
    ReferenceField, EmbeddedDocumentListField, CASCADE
)
from werkzeug.security import generate_password_hash, check_password_hash


class User(Document):
    meta = {'collection': 'users'}
    username = StringField(required=True, unique=True, max_length=80)
    password_hash = StringField(required=True, max_length=256)
    role = StringField(default='user', max_length=20)  # 'admin' or 'user'

    def set_password(self, password: str) -> None:
        """Encapsulate password hashing logic."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Encapsulate password verification logic."""
        return check_password_hash(self.password_hash, password)

    def is_admin(self) -> bool:
        """Domain rule: check if user holds administrator privileges."""
        return self.role == 'admin'

    def __repr__(self):
        return f'<User id={self.id} username={self.username} role={self.role}>'


class Product(Document):
    meta = {'collection': 'products'}
    name = StringField(required=True, max_length=120)
    description = StringField()
    price = FloatField(required=True)
    stock = IntField(default=0)
    image_url = StringField(max_length=255)

    def has_sufficient_stock(self, quantity: int) -> bool:
        """Check if requested quantity is available in stock."""
        return self.stock >= quantity

    def reduce_stock(self, quantity: int) -> bool:
        """Deduct stock for purchase; return True if successful."""
        if self.has_sufficient_stock(quantity):
            self.stock -= quantity
            self.save()
            return True
        return False

    def restore_stock(self, quantity: int) -> None:
        """Restore stock (e.g. in case of transaction rollback)."""
        self.stock += quantity
        self.save()

    def update_stock(self, amount: int) -> bool:
        """Legacy helper method delegating to reduce/restore stock."""
        if amount < 0:
            return self.reduce_stock(abs(amount))
        else:
            self.restore_stock(amount)
            return True

    def __repr__(self):
        return f'<Product id={self.id} name={self.name} price={self.price} stock={self.stock}>'


class CartItem(EmbeddedDocument):
    product = ReferenceField(Product, required=True)
    quantity = IntField(default=1)

    def get_subtotal(self) -> float:
        """Calculate line item subtotal price."""
        if not self.product:
            return 0.0
        return self.product.price * self.quantity

    def add_quantity(self, amount: int) -> None:
        """Increase item quantity."""
        self.quantity += amount

    def __repr__(self):
        return f'<CartItem product={self.product.name if self.product else None} qty={self.quantity}>'


class Cart(Document):
    meta = {'collection': 'carts'}
    user = ReferenceField(User, required=True, unique=True, reverse_delete_rule=CASCADE)
    items = EmbeddedDocumentListField(CartItem)

    def is_empty(self) -> bool:
        """Check if cart contains no items."""
        return len(self.items) == 0

    def find_item(self, product_id) -> CartItem:
        """Search for a cart item matching a product ID."""
        str_id = str(product_id)
        for item in self.items:
            if item.product and str(item.product.id) == str_id:
                return item
        return None

    def add_product(self, product: Product, quantity: int = 1) -> CartItem:
        """Domain action: Add product or update quantity in cart."""
        existing_item = self.find_item(product.id)
        if existing_item:
            existing_item.add_quantity(quantity)
        else:
            existing_item = CartItem(product=product, quantity=quantity)
            self.items.append(existing_item)
        self.save()
        return existing_item

    def clear(self) -> None:
        """Domain action: Empty all items from cart."""
        self.items = []
        self.save()

    def get_total(self) -> float:
        """Calculate total price of all items in cart."""
        return sum(item.get_subtotal() for item in self.items)

    def __repr__(self):
        return f'<Cart id={self.id} user={self.user.username if self.user else None} items={len(self.items)}>'


class OrderItem(EmbeddedDocument):
    product = ReferenceField(Product, required=True)
    quantity = IntField(required=True)
    price = FloatField(required=True)

    def get_subtotal(self) -> float:
        """Calculate order item subtotal."""
        return self.price * self.quantity

    def __repr__(self):
        return f'<OrderItem product={self.product.name if self.product else None} qty={self.quantity}>'


class Order(Document):
    meta = {'collection': 'orders'}
    user = ReferenceField(User, required=True, reverse_delete_rule=CASCADE)
    total_amount = FloatField(required=True)
    status = StringField(default='Pending', max_length=50)
    items = EmbeddedDocumentListField(OrderItem)

    @classmethod
    def create_from_cart(cls, user: User, cart: Cart) -> tuple:
        """
        Factory method: Process checkout and construct an Order from a Cart.

        Returns:
            (Order, None) — on success
            (None, str)   — on failure with error message
        """
        if cart.is_empty():
            return None, 'Your cart is empty.'

        total_amount = cart.get_total()
        order_items = []
        deducted_products = []

        # Validate & deduct stock for all items
        for item in cart.items:
            product = item.product
            if not product or not product.reduce_stock(item.quantity):
                # Rollback previous stock deductions if any failure occurs
                for prod, qty in deducted_products:
                    prod.restore_stock(qty)
                prod_name = product.name if product else 'Unknown product'
                return None, f'Not enough stock for {prod_name}.'

            deducted_products.append((product, item.quantity))
            order_items.append(
                OrderItem(
                    product=product,
                    quantity=item.quantity,
                    price=product.price
                )
            )

        # Create and persist order object
        order = cls(
            user=user,
            total_amount=total_amount,
            status='Completed',
            items=order_items
        )
        order.save()

        # Domain action: clear cart after successful order creation
        cart.clear()

        return order, None

    def __repr__(self):
        return f'<Order id={self.id} user={self.user.username if self.user else None} total={self.total_amount} status={self.status}>'
