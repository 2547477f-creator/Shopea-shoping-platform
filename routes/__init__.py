from routes.auth_views import auth_bp, RegisterView, LoginView, LogoutView
from routes.cart_views import cart_bp, CartView, AddToCartView, CheckoutView, RemoveFromCartView
from routes.index_view import IndexView
from routes.product_detail_view import ProductDetailView
from routes.add_product_view import AddProductView
from routes.edit_product_view import EditProductView, DeleteProductView
from routes.product_routes import product_bp

__all__ = [
    'auth_bp',
    'cart_bp',
    'product_bp',
    'RegisterView',
    'LoginView',
    'LogoutView',
    'IndexView',
    'ProductDetailView',
    'AddProductView',
    'EditProductView',
    'DeleteProductView',
    'CartView',
    'AddToCartView',
    'CheckoutView',
    'RemoveFromCartView'
]
