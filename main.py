# ==============================================================================
# Shopea E-Commerce Platform
# Consolidated Single-File Architecture (main.py)
#
# Design Patterns & OOAD / OOP Architecture:
# - Domain Model Pattern: Rich domain entities encapsulating business logic (User, Product, Cart, CartItem, Order, OrderItem)
# - Factory Method Pattern: Order.create_from_cart() encapsulates complex creation & domain invariants
# - Service Layer Pattern: AuthService, ProductService, CartService decouple presentation from data persistence
# - Class-Based Views (OOP Presentation Layer): MethodView implementations for Auth, Product, and Cart
# - Application Factory Pattern: ShopeaApp / create_app encapsulates Flask configuration & initialization
# ==============================================================================

import os
import uuid
from typing import Optional, Tuple, List
from flask import Flask, Blueprint, render_template, request, redirect, url_for, flash, session, abort
from flask.views import MethodView
from werkzeug.utils import secure_filename
from mongoengine import (
    connect, Document, EmbeddedDocument, StringField, FloatField, IntField,
    ReferenceField, EmbeddedDocumentListField, CASCADE
)
from mongoengine.errors import DoesNotExist, ValidationError
from werkzeug.security import generate_password_hash, check_password_hash

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

def allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS



# ==============================================================================
# 1. CONFIGURATION LAYER
# ==============================================================================

class Config:
    """Base configuration class."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'super_secret_shopea_key')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    @staticmethod
    def init_app(app: Flask) -> None:
        pass


class DevelopmentConfig(Config):
    """Development configuration with debugging enabled."""
    DEBUG = True
    MONGODB_HOST = os.environ.get(
        'DEV_MONGO_URI',
        'mongodb://localhost:27017/shopea'
    )


class ProductionConfig(Config):
    """Production configuration for deployed environments."""
    DEBUG = False
    MONGODB_HOST = os.environ.get(
        'MONGO_URI',
        'mongodb://localhost:27017/shopea_prod'
    )


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig,
}


# ==============================================================================
# 2. DOMAIN MODEL LAYER (OOP / UML Classes)
# ==============================================================================

class User(Document):
    """
    User Domain Entity.
    Encapsulates identity, role-based authorization, and credential hashing.
    """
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

    def __repr__(self) -> str:
        return f'<User id={self.id} username={self.username} role={self.role}>'


class Product(Document):
    """
    Product Aggregate Root.
    Encapsulates stock management, inventory validation, pricing, and seller/owner authorization.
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
        Authorization Domain Rule:
        Only the user who uploaded the product (seller) or an administrator can edit/delete it.
        """
        if not user:
            return False
        if user.is_admin():
            return True
        return self.seller is not None and str(self.seller.id) == str(user.id)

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
        """Restore stock (e.g., during transaction rollbacks or cancellations)."""
        self.stock += quantity
        self.save()

    def update_stock(self, amount: int) -> bool:
        """Helper method delegating to reduce/restore stock."""
        if amount < 0:
            return self.reduce_stock(abs(amount))
        else:
            self.restore_stock(amount)
            return True

    def __repr__(self) -> str:
        return f'<Product id={self.id} name={self.name} price={self.price} stock={self.stock}>'



class CartItem(EmbeddedDocument):
    """
    CartItem Value/Embedded Object.
    Encapsulates quantity and line-item subtotal computation.
    """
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

    def __repr__(self) -> str:
        return f'<CartItem product={self.product.name if self.product else None} qty={self.quantity}>'


class Cart(Document):
    """
    Cart Aggregate Root.
    Manages customer shopping cart lifecycle, adding items, and total pricing.
    """
    meta = {'collection': 'carts'}
    user = ReferenceField(User, required=True, unique=True, reverse_delete_rule=CASCADE)
    items = EmbeddedDocumentListField(CartItem)

    def is_empty(self) -> bool:
        """Check if cart contains no items."""
        return len(self.items) == 0

    def find_item(self, product_id) -> Optional[CartItem]:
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

    def remove_product(self, product_id) -> bool:
        """Domain action: Remove product from cart by product ID."""
        str_id = str(product_id)
        original_count = len(self.items)
        self.items = [item for item in self.items if item.product and str(item.product.id) != str_id]
        if len(self.items) != original_count:
            self.save()
            return True
        return False

    def clear(self) -> None:
        """Domain action: Empty all items from cart."""
        self.items = []
        self.save()

    def get_total(self) -> float:
        """Calculate total price of all items in cart."""
        return sum(item.get_subtotal() for item in self.items)

    def __repr__(self) -> str:
        return f'<Cart id={self.id} user={self.user.username if self.user else None} items={len(self.items)}>'


class OrderItem(EmbeddedDocument):
    """
    OrderItem Value/Embedded Object representing snapshot of product and price at purchase.
    """
    product = ReferenceField(Product, required=True)
    quantity = IntField(required=True)
    price = FloatField(required=True)

    def get_subtotal(self) -> float:
        """Calculate order item subtotal."""
        return self.price * self.quantity

    def __repr__(self) -> str:
        return f'<OrderItem product={self.product.name if self.product else None} qty={self.quantity}>'


class Order(Document):
    """
    Order Aggregate Root.
    Created via Factory Method from Cart with inventory validation and rollback protection.
    """
    meta = {'collection': 'orders'}
    user = ReferenceField(User, required=True, reverse_delete_rule=CASCADE)
    total_amount = FloatField(required=True)
    status = StringField(default='Pending', max_length=50)
    items = EmbeddedDocumentListField(OrderItem)

    @classmethod
    def create_from_cart(cls, user: User, cart: Cart) -> Tuple[Optional['Order'], Optional[str]]:
        """
        Factory Method: Process checkout and construct an Order from a Cart.
        Applies domain invariants, stock deductions, and rollback on failure.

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

    def __repr__(self) -> str:
        return f'<Order id={self.id} user={self.user.username if self.user else None} total={self.total_amount} status={self.status}>'


# ==============================================================================
# 3. SERVICE LAYER (Application Business Logic)
# ==============================================================================

class AuthService:
    """Application Service for managing authentication workflows and session state."""

    @staticmethod
    def get_current_user() -> Optional[User]:
        """Return the currently logged-in User domain object, or None."""
        if 'user_id' in session:
            try:
                return User.objects.get(id=session['user_id'])
            except (DoesNotExist, ValidationError):
                session.pop('user_id', None)
                return None
        return None

    @staticmethod
    def register(username: str, password: str, confirm_password: str) -> Tuple[Optional[User], Optional[str]]:
        """
        Attempt to register a new regular user.

        Returns:
            (User, None)  — on success
            (None, str)   — on failure, with error message
        """
        username = (username or '').strip()
        if not username:
            return None, 'กรุณากรอกชื่อผู้ใช้'
        if len(username) < 3:
            return None, 'ชื่อผู้ใช้ต้องมีความยาวอย่างน้อย 3 ตัวอักษร'
        if not password:
            return None, 'กรุณากรอกรหัสผ่าน'
        if len(password) < 4:
            return None, 'รหัสผ่านต้องมีความยาวอย่างน้อย 4 ตัวอักษร'
        if password != confirm_password:
            return None, 'รหัสผ่านและยืนยันรหัสผ่านไม่ตรงกัน'

        if User.objects(username=username).first():
            return None, 'ชื่อผู้ใช้นี้ถูกใช้งานแล้ว กรุณาเลือกชื่ออื่น'

        user = User(username=username, role='user')
        user.set_password(password)
        user.save()
        return user, None

    @staticmethod
    def login(username: str, password: str) -> Tuple[Optional[User], Optional[str]]:
        """
        Attempt to authenticate a user.

        Returns:
            (User, None)  — on success
            (None, str)   — on failure, with error message
        """
        user = User.objects(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = str(user.id)
            return user, None
        return None, 'Invalid username or password.'

    @staticmethod
    def logout() -> None:
        """Remove the current user from session."""
        session.pop('user_id', None)

    @staticmethod
    def is_admin(user: Optional[User]) -> bool:
        """Delegate role check to User domain object."""
        return user is not None and user.is_admin()


class ProductService:
    """Application Service handling product queries, commands, and initial data seeding."""

    @staticmethod
    def get_all() -> List[Product]:
        """Return all products."""
        return list(Product.objects.all())

    @staticmethod
    def search(query: str) -> List[Product]:
        """Return products matching the search query (case-insensitive)."""
        return list(Product.objects(name__icontains=query))

    @staticmethod
    def get_by_id(product_id: str) -> Product:
        """Return a product by ID, or raise 404."""
        try:
            return Product.objects.get(id=product_id)
        except (DoesNotExist, ValidationError):
            abort(404)

    @staticmethod
    def add_product(name: str, description: str, price: float,
                    stock: int, image_url: str, seller: Optional[User] = None) -> Product:
        """Create and persist a new product entity with its seller."""
        product = Product(
            name=name,
            description=description,
            price=price,
            stock=stock,
            image_url=image_url,
            seller=seller
        )
        product.save()
        return product

    @staticmethod
    def update_product(product_id: str, user: User, name: str,
                       description: str, price: float, stock: int,
                       image_url: str) -> Tuple[Optional[Product], Optional[str]]:
        """
        Update an existing product if user is the owner or an admin.

        Returns:
            (Product, None) — on success
            (None, str)     — on authorization or validation error
        """
        product = ProductService.get_by_id(product_id)
        if not product.can_be_managed_by(user):
            return None, 'คุณไม่มีสิทธิ์แก้ไขสินค้านี้ (เฉพาะเจ้าของสินค้าหรือ Admin เท่านั้น)'

        product.name = name
        product.description = description
        product.price = price
        product.stock = stock
        product.image_url = image_url
        product.save()
        return product, None

    @staticmethod
    def delete_product(product_id: str, user: User) -> Tuple[bool, Optional[str]]:
        """
        Delete an existing product if user is the owner or an admin.

        Returns:
            (True, None) — on success
            (False, str) — on authorization or validation error
        """
        product = ProductService.get_by_id(product_id)
        if not product.can_be_managed_by(user):
            return False, 'คุณไม่มีสิทธิ์ลบสินค้านี้ (เฉพาะเจ้าของสินค้าหรือ Admin เท่านั้น)'

        product.delete()
        return True, None

    @staticmethod
    def seed_data() -> None:
        """Seed the database with initial admin user, regular user, and sample products."""
        try:
            if User.objects.first():
                return  # Database already seeded

            admin = User(username='admin', role='admin')
            admin.set_password('admin123')
            admin.save()

            user1 = User(username='user1')
            user1.set_password('user123')
            user1.save()
        except Exception as e:
            # Handle cases where DB might not be connected yet during build/test
            print(f"[Seed Data Note]: {e}")


class CartService:
    """Application Service for managing cart aggregation and checkout workflows."""

    @staticmethod
    def get_or_create_cart(user: User) -> Cart:
        """Return the user's cart aggregate, creating one if it does not exist."""
        cart = Cart.objects(user=user).first()
        if not cart:
            cart = Cart(user=user, items=[])
            cart.save()
        return cart

    @staticmethod
    def add_item(user: User, product_id: str, quantity: int = 1) -> Tuple[Optional[Cart], Optional[str]]:
        """
        Add a product to the user's cart by delegating to Cart domain methods.

        Returns:
            (Cart, None)  — on success
            (None, str)   — on failure, with error message
        """
        try:
            product = Product.objects.get(id=product_id)
        except (DoesNotExist, ValidationError):
            return None, 'Product not found.'

        if not product.has_sufficient_stock(quantity):
            return None, f'Not enough stock. Only {product.stock} available.'

        cart = CartService.get_or_create_cart(user)
        cart.add_product(product, quantity)
        return cart, None

    @staticmethod
    def remove_item(user: User, product_id: str) -> bool:
        """Remove an item from the user's cart."""
        cart = CartService.get_or_create_cart(user)
        return cart.remove_product(product_id)

    @staticmethod
    def checkout(user: User) -> Tuple[Optional[Order], Optional[str]]:
        """
        Process checkout by delegating order creation to the Order domain factory.

        Returns:
            (Order, None)  — on success
            (None, str)    — on failure, with error message
        """
        cart = CartService.get_or_create_cart(user)
        return Order.create_from_cart(user, cart)


# ==============================================================================
# 4. PRESENTATION LAYER (OOP Class-Based Views)
# ==============================================================================

# Blueprints keep URL routing namespaces intact ('auth.*', 'product.*', 'cart.*')
auth_bp = Blueprint('auth', __name__)
product_bp = Blueprint('product', __name__)
cart_bp = Blueprint('cart', __name__)


# --- Auth Views ---
class RegisterView(MethodView):
    """Handles GET and POST for /register."""

    def get(self):
        user = AuthService.get_current_user()
        if user:
            return redirect(url_for('product.index'))
        return render_template('register.html')

    def post(self):
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        user, error = AuthService.register(username, password, confirm_password)
        if user:
            flash('สมัครสมาชิกสำเร็จเรียบร้อย! กรุณาเข้าสู่ระบบ', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash(error, 'danger')
            return render_template('register.html', username=username)


class LoginView(MethodView):
    """Handles GET and POST for /login."""

    def get(self):
        user = AuthService.get_current_user()
        if user:
            return redirect(url_for('product.index'))
        return render_template('login.html')

    def post(self):
        username = request.form.get('username', '')
        password = request.form.get('password', '')

        user, error = AuthService.login(username, password)
        if user:
            flash('Logged in successfully.', 'success')
            return redirect(url_for('product.index'))
        else:
            flash(error, 'danger')
            return render_template('login.html')


class LogoutView(MethodView):
    """Handles GET for /logout."""

    def get(self):
        AuthService.logout()
        flash('Logged out.', 'info')
        return redirect(url_for('product.index'))


auth_bp.add_url_rule('/register', view_func=RegisterView.as_view('register'), methods=['GET', 'POST'])
auth_bp.add_url_rule('/login', view_func=LoginView.as_view('login'), methods=['GET', 'POST'])
auth_bp.add_url_rule('/logout', view_func=LogoutView.as_view('logout'), methods=['GET'])


# --- Product Views ---
class IndexView(MethodView):
    """Handles GET for / — homepage with product listing and search."""

    def get(self):
        query = request.args.get('q')
        if query:
            products = ProductService.search(query)
        else:
            products = ProductService.get_all()
        user = AuthService.get_current_user()
        return render_template('index.html', products=products, user=user)


class ProductDetailView(MethodView):
    """Handles GET for /product/<product_id>."""

    def get(self, product_id):
        product = ProductService.get_by_id(product_id)
        user = AuthService.get_current_user()
        can_manage = product.can_be_managed_by(user)
        return render_template('product.html', product=product, user=user, can_manage=can_manage)


class AddProductView(MethodView):
    """Handles GET and POST for /add_product — logged-in users only."""

    def _require_user(self):
        """Return the logged-in user or None if unauthorized."""
        user = AuthService.get_current_user()
        if not user:
            flash('กรุณาเข้าสู่ระบบก่อนลงขายสินค้า', 'warning')
            return None, redirect(url_for('auth.login'))
        return user, None

    def get(self):
        user, error_redirect = self._require_user()
        if error_redirect:
            return error_redirect
        return render_template('add_product.html', user=user)

    def post(self):
        user, error_redirect = self._require_user()
        if error_redirect:
            return error_redirect

        name = request.form.get('name', '')
        description = request.form.get('description', '')
        try:
            price = float(request.form.get('price', 0.0))
            stock = int(request.form.get('stock', 0))
        except ValueError:
            flash('ราคาหรือจำนวนสต็อกไม่ถูกต้อง', 'danger')
            return render_template('add_product.html', user=user)

        # Image upload handling: local file takes priority, fallback to image_url or default
        image_url = request.form.get('image_url', '').strip()
        file = request.files.get('image_file')
        if file and file.filename and allowed_file(file.filename):
            ext = file.filename.rsplit('.', 1)[1].lower()
            unique_filename = f"{uuid.uuid4().hex}.{ext}"
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            file.save(file_path)
            image_url = url_for('static', filename=f"uploads/{unique_filename}")
        elif not image_url:
            image_url = 'https://images.unsplash.com/photo-1526170375885-4d8ecf77b99f?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80'

        ProductService.add_product(name, description, price, stock, image_url, seller=user)
        flash('เพิ่มสินค้าลงขายสำเร็จเรียบร้อยแล้ว', 'success')
        return redirect(url_for('product.index'))


class EditProductView(MethodView):
    """Handles GET and POST for /product/<product_id>/edit — owner or admin only."""

    def get(self, product_id):
        user = AuthService.get_current_user()
        if not user:
            flash('กรุณาเข้าสู่ระบบก่อนดำเนินการ', 'warning')
            return redirect(url_for('auth.login'))

        product = ProductService.get_by_id(product_id)
        if not product.can_be_managed_by(user):
            flash('คุณไม่มีสิทธิ์แก้ไขสินค้านี้ (เฉพาะเจ้าของสินค้าหรือ Admin เท่านั้น)', 'danger')
            return redirect(url_for('product.detail', product_id=product.id))

        return render_template('edit_product.html', product=product, user=user)

    def post(self, product_id):
        user = AuthService.get_current_user()
        if not user:
            flash('กรุณาเข้าสู่ระบบก่อนดำเนินการ', 'warning')
            return redirect(url_for('auth.login'))

        name = request.form.get('name', '')
        description = request.form.get('description', '')
        try:
            price = float(request.form.get('price', 0.0))
            stock = int(request.form.get('stock', 0))
        except ValueError:
            flash('ราคาหรือจำนวนสต็อกไม่ถูกต้อง', 'danger')
            product = ProductService.get_by_id(product_id)
            return render_template('edit_product.html', product=product, user=user)

        existing_product = ProductService.get_by_id(product_id)
        image_url = request.form.get('image_url', '').strip() or existing_product.image_url

        file = request.files.get('image_file')
        if file and file.filename and allowed_file(file.filename):
            ext = file.filename.rsplit('.', 1)[1].lower()
            unique_filename = f"{uuid.uuid4().hex}.{ext}"
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            file.save(file_path)
            image_url = url_for('static', filename=f"uploads/{unique_filename}")

        product, error = ProductService.update_product(
            product_id, user, name, description, price, stock, image_url
        )
        if error:
            flash(error, 'danger')
            return redirect(url_for('product.detail', product_id=product_id))

        flash('แก้ไขข้อมูลสินค้าสำเร็จเรียบร้อย', 'success')
        return redirect(url_for('product.detail', product_id=product.id))


class DeleteProductView(MethodView):
    """Handles POST for /product/<product_id>/delete — owner or admin only."""

    def post(self, product_id):
        user = AuthService.get_current_user()
        if not user:
            flash('กรุณาเข้าสู่ระบบก่อนดำเนินการ', 'warning')
            return redirect(url_for('auth.login'))

        success, error = ProductService.delete_product(product_id, user)
        if error:
            flash(error, 'danger')
            return redirect(url_for('product.detail', product_id=product_id))

        flash('ลบสินค้าเรียบร้อยแล้ว', 'success')
        return redirect(url_for('product.index'))


product_bp.add_url_rule('/', view_func=IndexView.as_view('index'), methods=['GET'])
product_bp.add_url_rule('/product/<string:product_id>', view_func=ProductDetailView.as_view('detail'), methods=['GET'])
product_bp.add_url_rule('/add_product', view_func=AddProductView.as_view('add_product'), methods=['GET', 'POST'])
product_bp.add_url_rule('/admin/add_product', view_func=AddProductView.as_view('admin_add_product'), methods=['GET', 'POST'])
product_bp.add_url_rule('/product/<string:product_id>/edit', view_func=EditProductView.as_view('edit_product'), methods=['GET', 'POST'])
product_bp.add_url_rule('/product/<string:product_id>/delete', view_func=DeleteProductView.as_view('delete_product'), methods=['POST'])


# --- Cart Views ---
class CartView(MethodView):
    """Handles GET for /cart."""

    def get(self):
        user = AuthService.get_current_user()
        if not user:
            return redirect(url_for('auth.login'))
        cart = CartService.get_or_create_cart(user)
        return render_template('cart.html', cart=cart, user=user)


class AddToCartView(MethodView):
    """Handles POST for /add_to_cart/<product_id>."""

    def post(self, product_id):
        user = AuthService.get_current_user()
        if not user:
            return redirect(url_for('auth.login'))

        quantity = int(request.form.get('quantity', 1))
        action = request.form.get('action', 'add')
        cart, error = CartService.add_item(user, product_id, quantity)

        if error:
            flash(error, 'warning')
            return redirect(url_for('product.detail', product_id=product_id))

        if action == 'buy_now':
            flash('นำสินค้าใส่รถเข็นเรียบร้อยแล้ว ดำเนินการชำระเงินได้ทันที', 'success')
            return redirect(url_for('cart.view'))

        flash('เพิ่มสินค้าลงในรถเข็นสำเร็จ', 'success')
        return redirect(url_for('product.detail', product_id=product_id))


class CheckoutView(MethodView):
    """Handles POST for /checkout."""

    def post(self):
        user = AuthService.get_current_user()
        if not user:
            return redirect(url_for('auth.login'))

        order, error = CartService.checkout(user)

        if error:
            flash(error, 'danger')
            return redirect(url_for('cart.view'))

        flash('Order placed successfully!', 'success')
        return redirect(url_for('product.index'))


class RemoveFromCartView(MethodView):
    """Handles POST for /remove_from_cart/<product_id>."""

    def post(self, product_id):
        user = AuthService.get_current_user()
        if not user:
            return redirect(url_for('auth.login'))

        CartService.remove_item(user, product_id)
        flash('ลบสินค้าออกจากรถเข็นแล้ว', 'info')
        return redirect(url_for('cart.view'))


cart_bp.add_url_rule('/cart', view_func=CartView.as_view('view'), methods=['GET'])
cart_bp.add_url_rule('/add_to_cart/<string:product_id>', view_func=AddToCartView.as_view('add'), methods=['POST'])
cart_bp.add_url_rule('/remove_from_cart/<string:product_id>', view_func=RemoveFromCartView.as_view('remove'), methods=['POST'])
cart_bp.add_url_rule('/checkout', view_func=CheckoutView.as_view('checkout'), methods=['POST'])


# ==============================================================================
# 5. APPLICATION FACTORY & SYSTEM ENTRY POINT
# ==============================================================================

def create_app(config_name: Optional[str] = None) -> Flask:
    """
    Application Factory Pattern.
    Builds and configures the Flask application instance, registers Blueprints,
    connects to MongoDB, and triggers domain seeding.
    """
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__)
    cfg = config.get(config_name, DevelopmentConfig)
    app.config.from_object(cfg)
    cfg.init_app(app)

    upload_folder = os.path.join(app.root_path, 'static', 'uploads')
    os.makedirs(upload_folder, exist_ok=True)
    app.config['UPLOAD_FOLDER'] = upload_folder
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max limit

    # Initialize MongoEngine connection
    try:
        connect(host=app.config['MONGODB_HOST'])
    except Exception as e:
        print(f"[MongoDB Connection Note]: {e}")

    # Register Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(product_bp)
    app.register_blueprint(cart_bp)

    # Seed initial data
    with app.app_context():
        ProductService.seed_data()

    return app


# Application entry instance
app = create_app()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
