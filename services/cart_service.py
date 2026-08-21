from models import Product, Cart, Order
from mongoengine.errors import DoesNotExist, ValidationError


class CartService:
    """Application Service for managing cart and checkout workflows."""

    @staticmethod
    def get_or_create_cart(user) -> Cart:
        """Return the user's cart aggregate, creating one if it does not exist."""
        cart = Cart.objects(user=user).first()
        if not cart:
            cart = Cart(user=user, items=[])
            cart.save()
        return cart

    @staticmethod
    def add_item(user, product_id: str, quantity: int = 1) -> tuple:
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
    def checkout(user) -> tuple:
        """
        Process checkout by delegating order creation to the Order domain factory.

        Returns:
            (Order, None)  — on success
            (None, str)    — on failure, with error message
        """
        cart = CartService.get_or_create_cart(user)
        return Order.create_from_cart(user, cart)
