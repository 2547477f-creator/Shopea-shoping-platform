from typing import Optional, Tuple
from mongoengine import (
    Document, EmbeddedDocument, StringField, FloatField, IntField,
    ReferenceField, EmbeddedDocumentListField, CASCADE
)
from werkzeug.security import generate_password_hash, check_password_hash


class User(Document):
    """
    คลาสข้อมูลผู้ใช้งาน (Domain Entity)
    ทำหน้าที่เก็บข้อมูลผู้ใช้ ตรวจสอบบทบาท และจัดการรหัสผ่านตามหลัก Encapsulation
    """
    meta = {'collection': 'users'}
    username = StringField(required=True, unique=True, max_length=80)
    password_hash = StringField(required=True, max_length=256)
    role = StringField(default='user', max_length=20)

    def set_password(self, password: str) -> None:
        """แปลงรหัสผ่านเป็นรหัสแฮชเพื่อความปลอดภัย"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """ตรวจสอบความถูกต้องของรหัสผ่านกับค่าแฮช"""
        return check_password_hash(self.password_hash, password)

    def is_admin(self) -> bool:
        """ตรวจสอบว่าผู้ใช้งานเป็นผู้ดูแลระบบหรือไม่"""
        return self.role == 'admin'

    def __repr__(self) -> str:
        return f'<User id={self.id} username={self.username} role={self.role}>'


class Product(Document):
    """
    คลาสข้อมูลสินค้าหลัก (Domain Entity)
    จัดการข้อมูลสินค้า การตรวจสอบสต็อก และสิทธิ์การจัดการสินค้า
    """
    meta = {'collection': 'products'}
    name = StringField(required=True, max_length=120)
    description = StringField()
    price = FloatField(required=True)
    stock = IntField(default=0)
    image_url = StringField(max_length=255)
    seller = ReferenceField(User, reverse_delete_rule=CASCADE, null=True)

    def can_be_managed_by(self, user: Optional[User]) -> bool:
        """
        กฎการตรวจสอบสิทธิ์การจัดการสินค้า (เจ้าของหรือ Admin)
        """
        if not user:
            return False
        if user.is_admin():
            return True
        return self.seller is not None and str(self.seller.id) == str(user.id)

    def has_sufficient_stock(self, quantity: int) -> bool:
        """ตรวจสอบว่าจำนวนสินค้าในสต็อกเพียงพอหรือไม่"""
        return self.stock >= quantity

    def reduce_stock(self, quantity: int) -> bool:
        """ตัดจำนวนสินค้าออกจากสต็อกเมื่อมีการสั่งซื้อ"""
        if self.has_sufficient_stock(quantity):
            self.stock -= quantity
            self.save()
            return True
        return False

    def restore_stock(self, quantity: int) -> None:
        """คืนสต็อกสินค้าเมื่อการสั่งซื้อถูกยกเลิกหรือมีข้อผิดพลาด"""
        self.stock += quantity
        self.save()

    def update_stock(self, amount: int) -> bool:
        """ปรับปรุงยอดสินค้าในคลัง"""
        if amount < 0:
            return self.reduce_stock(abs(amount))
        else:
            self.restore_stock(amount)
            return True

    def __repr__(self) -> str:
        return f'<Product id={self.id} name={self.name} price={self.price} stock={self.stock}>'


class CartItem(EmbeddedDocument):
    """
    คลาสรายการย่อยในรถเข็น (Value Object / Embedded Document)
    """
    product = ReferenceField(Product, required=True)
    quantity = IntField(default=1)

    def get_subtotal(self) -> float:
        """คำนวณยอดเงินรวมเฉพาะรายการนี้"""
        if not self.product:
            return 0.0
        return self.product.price * self.quantity

    def add_quantity(self, amount: int) -> None:
        """เพิ่มจำนวนสินค้าในรายการ"""
        self.quantity += amount

    def __repr__(self) -> str:
        return f'<CartItem product={self.product.name if self.product else None} qty={self.quantity}>'


class Cart(Document):
    """
    คลาสรถเข็นสินค้า (Aggregate Root)
    จัดการวงจรชีวิตของรถเข็น การเพิ่ม/ลบสินค้า และคำนวณยอดรวม
    """
    meta = {'collection': 'carts'}
    user = ReferenceField(User, required=True, unique=True, reverse_delete_rule=CASCADE)
    items = EmbeddedDocumentListField(CartItem)

    def is_empty(self) -> bool:
        """ตรวจสอบว่ารถเข็นว่างหรือไม่"""
        return len(self.items) == 0

    def find_item(self, product_id) -> Optional[CartItem]:
        """ค้นหารายการสินค้าในรถเข็นตาม id สินค้า"""
        str_id = str(product_id)
        for item in self.items:
            if item.product and str(item.product.id) == str_id:
                return item
        return None

    def add_product(self, product: Product, quantity: int = 1) -> CartItem:
        """เพิ่มสินค้าหรือเพิ่มจำนวนสินค้าลงในรถเข็น"""
        existing_item = self.find_item(product.id)
        if existing_item:
            existing_item.add_quantity(quantity)
        else:
            existing_item = CartItem(product=product, quantity=quantity)
            self.items.append(existing_item)
        self.save()
        return existing_item

    def remove_product(self, product_id) -> bool:
        """นำสินค้าออกจากรถเข็นตามรหัสสินค้า"""
        str_id = str(product_id)
        original_count = len(self.items)
        self.items = [item for item in self.items if item.product and str(item.product.id) != str_id]
        if len(self.items) != original_count:
            self.save()
            return True
        return False

    def clear(self) -> None:
        """ล้างรายการสินค้าทั้งหมดออกจากรถเข็น"""
        self.items = []
        self.save()

    def get_total(self) -> float:
        """คำนวณยอดรวมสุทธิของสินค้าทั้งหมดในรถเข็น"""
        return sum(item.get_subtotal() for item in self.items)

    def __repr__(self) -> str:
        return f'<Cart id={self.id} user={self.user.username if self.user else None} items={len(self.items)}>'


class OrderItem(EmbeddedDocument):
    """
    คลาสรายการสินค้าในคำสั่งซื้อ (Value Object / Embedded Document)
    จัดเก็บบันทึก snapshot ราคาสินค้า ณ เวลาสั่งซื้อ
    """
    product = ReferenceField(Product, required=True)
    quantity = IntField(required=True)
    price = FloatField(required=True)

    def get_subtotal(self) -> float:
        """คำนวณยอดเงินรวมเฉพาะรายการนี้ในคำสั่งซื้อ"""
        return self.price * self.quantity

    def __repr__(self) -> str:
        return f'<OrderItem product={self.product.name if self.product else None} qty={self.quantity}>'


class Order(Document):
    """
    คลาสคำสั่งซื้อสินค้า (Aggregate Root)
    """
    meta = {'collection': 'orders'}
    user = ReferenceField(User, required=True, reverse_delete_rule=CASCADE)
    total_amount = FloatField(required=True)
    status = StringField(default='Pending', max_length=50)
    items = EmbeddedDocumentListField(OrderItem)

    @classmethod
    def create_from_cart(cls, user: User, cart: Cart) -> Tuple[Optional['Order'], Optional[str]]:
        """
        Factory Method สำหรับสร้างคำสั่งซื้อจากรถเข็น
        พร้อมตรวจสอบสต็อกและ rollback อัตโนมัติหากสินค้าไม่พอ
        """
        if cart.is_empty():
            return None, 'รถเข็นของคุณยังไม่มีสินค้า'

        total_amount = cart.get_total()
        order_items = []
        deducted_products = []

        for item in cart.items:
            product = item.product
            if not product or not product.reduce_stock(item.quantity):
                # Rollback สต็อกที่ตัดไปแล้ว
                for prod, qty in deducted_products:
                    prod.restore_stock(qty)
                prod_name = product.name if product else 'สินค้าไม่ทราบชื่อ'
                return None, f'สินค้า {prod_name} มีจำนวนในสต็อกไม่เพียงพอ'

            deducted_products.append((product, item.quantity))
            order_items.append(
                OrderItem(
                    product=product,
                    quantity=item.quantity,
                    price=product.price
                )
            )

        order = cls(
            user=user,
            total_amount=total_amount,
            status='Completed',
            items=order_items
        )
        order.save()
        cart.clear()

        return order, None

    def __repr__(self) -> str:
        return f'<Order id={self.id} user={self.user.username if self.user else None} total={self.total_amount} status={self.status}>'
