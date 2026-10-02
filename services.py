from typing import Optional, Tuple, List
from flask import session, abort
from mongoengine.errors import DoesNotExist, ValidationError
from models import User, Product, Cart, Order


class AuthService:
    """คลาสบริการจัดการการยืนยันตัวตนและสถานะเซสชัน (Domain Service)"""

    @staticmethod
    def get_current_user() -> Optional[User]:
        """คืนค่าผู้ใช้งานปัจจุบันในเซสชัน"""
        if 'user_id' in session:
            try:
                return User.objects.get(id=session['user_id'])
            except (DoesNotExist, ValidationError):
                session.pop('user_id', None)
                return None
        return None

    @staticmethod
    def register(username: str, password: str, confirm_password: str) -> Tuple[Optional[User], Optional[str]]:
        """ดำเนินการตรวจสอบและสมัครสมาชิกผู้ใช้งานใหม่"""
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
        """ดำเนินการเข้าสู่ระบบ"""
        user = User.objects(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = str(user.id)
            return user, None
        return None, 'ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง'

    @staticmethod
    def logout() -> None:
        """ออกจากระบบโดยลบ session"""
        session.pop('user_id', None)

    @staticmethod
    def is_admin(user: Optional[User]) -> bool:
        """ตรวจสอบว่าผู้ใช้งานเป็นแอดมินหรือไม่"""
        return user is not None and user.is_admin()


class ProductService:
    """คลาสบริการจัดการสินค้า (Domain Service)"""

    @staticmethod
    def get_all() -> List[Product]:
        """ดึงรายการสินค้าทั้งหมด"""
        return list(Product.objects.all())

    @staticmethod
    def search(query: str) -> List[Product]:
        """ค้นหาสินค้าตามชื่อ"""
        return list(Product.objects(name__icontains=query))

    @staticmethod
    def get_by_id(product_id: str) -> Product:
        """ดึงสินค้าตาม id หากไม่พบจะส่งสถานะ 404"""
        try:
            return Product.objects.get(id=product_id)
        except (DoesNotExist, ValidationError):
            abort(404)

    @staticmethod
    def add_product(name: str, description: str, price: float,
                    stock: int, image_url: str, seller: Optional[User] = None) -> Product:
        """สร้างสินค้าใหม่และบันทึกลงระบบ"""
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
        """แก้ไขข้อมูลสินค้าพร้อมตรวจสอบสิทธิ์"""
        product = ProductService.get_by_id(product_id)
        if not product.can_be_managed_by(user):
            return None, 'คุณไม่มีสิทธิ์แก้ไขสินค้านี้ เฉพาะเจ้าของสินค้าหรือผู้ดูแลระบบเท่านั้น'

        product.name = name
        product.description = description
        product.price = price
        product.stock = stock
        product.image_url = image_url
        product.save()
        return product, None

    @staticmethod
    def delete_product(product_id: str, user: User) -> Tuple[bool, Optional[str]]:
        """ลบสินค้าพร้อมตรวจสอบสิทธิ์"""
        product = ProductService.get_by_id(product_id)
        if not product.can_be_managed_by(user):
            return False, 'คุณไม่มีสิทธิ์ลบสินค้านี้ เฉพาะเจ้าของสินค้าหรือผู้ดูแลระบบเท่านั้น'

        product.delete()
        return True, None

    @staticmethod
    def seed_data() -> None:
        """สร้างข้อมูลเริ่มต้นกรณีฐานข้อมูลยังว่างเปล่า"""
        try:
            if User.objects.first():
                return

            admin = User(username='admin', role='admin')
            admin.set_password('admin123')
            admin.save()

            user1 = User(username='user1')
            user1.set_password('user123')
            user1.save()
        except Exception as e:
            print(f"เกิดข้อผิดพลาดในการโหลดข้อมูลตั้งต้น {e}")


class CartService:
    """คลาสบริการจัดการรถเข็นและการสั่งซื้อ (Domain Service)"""

    @staticmethod
    def get_or_create_cart(user: User) -> Cart:
        """ดึงหรือสร้างรถเข็นของผู้ใช้"""
        cart = Cart.objects(user=user).first()
        if not cart:
            cart = Cart(user=user, items=[])
            cart.save()
        return cart

    @staticmethod
    def add_item(user: User, product_id: str, quantity: int = 1) -> Tuple[Optional[Cart], Optional[str]]:
        """เพิ่มสินค้าลงในรถเข็น"""
        try:
            product = Product.objects.get(id=product_id)
        except (DoesNotExist, ValidationError):
            return None, 'ไม่พบสินค้านี้ในระบบ'

        if not product.has_sufficient_stock(quantity):
            return None, f'สินค้ามีจำนวนไม่เพียงพอ คงเหลือในคลังเพียง {product.stock} ชิ้น'

        cart = CartService.get_or_create_cart(user)
        cart.add_product(product, quantity)
        return cart, None

    @staticmethod
    def remove_item(user: User, product_id: str) -> bool:
        """นำสินค้าออกจากรถเข็น"""
        cart = CartService.get_or_create_cart(user)
        return cart.remove_product(product_id)

    @staticmethod
    def checkout(user: User) -> Tuple[Optional[Order], Optional[str]]:
        """ดำเนินการสร้างคำสั่งซื้อจากรถเข็น"""
        cart = CartService.get_or_create_cart(user)
        return Order.create_from_cart(user, cart)
