from flask import abort
from models import User, Product
from mongoengine.errors import DoesNotExist, ValidationError


class ProductService:
    """Handles all product-related business logic."""

    @staticmethod
    def get_all() -> list:
        """Return all products."""
        return list(Product.objects.all())

    @staticmethod
    def search(query: str) -> list:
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
                    stock: int, image_url: str) -> Product:
        """Create and persist a new product."""
        product = Product(
            name=name,
            description=description,
            price=price,
            stock=stock,
            image_url=image_url
        )
        product.save()
        return product

    @staticmethod
    def seed_data():
        """Seed the database with initial admin user and sample products."""
        if User.objects.first():
            return  # Already seeded

        admin = User(username='admin', role='admin')
        admin.set_password('admin123')
        admin.save()

        user1 = User(username='user1')
        user1.set_password('user123')
        user1.save()

        sample_products = [
            Product(
                name='Wireless Mouse',
                description='High precision wireless mouse.',
                price=890.00,
                stock=50,
                image_url='https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80'
            ),
            Product(
                name='Mechanical Keyboard',
                description='RGB mechanical keyboard with blue switches.',
                price=3190.00,
                stock=30,
                image_url='https://images.unsplash.com/photo-1595225476474-87563907a212?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80'
            ),
            Product(
                name='Bluetooth Headphones',
                description='Noise cancelling over-ear headphones.',
                price=4200.00,
                stock=15,
                image_url='https://images.unsplash.com/photo-1505740420928-5e560c06d30e?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80'
            ),
            Product(
                name='Laptop Stand',
                description='Ergonomic aluminum laptop stand.',
                price=1290.00,
                stock=100,
                image_url='https://images.unsplash.com/photo-1527443195645-1133f7f28990?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80'
            ),
        ]
        Product.objects.insert(sample_products)
