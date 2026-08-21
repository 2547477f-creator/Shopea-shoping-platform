from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask.views import MethodView
from services.auth_service import AuthService
from services.cart_service import CartService

cart_bp = Blueprint('cart', __name__)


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
        cart, error = CartService.add_item(user, product_id, quantity)

        if error:
            flash(error, 'warning')
            return redirect(url_for('product.detail', product_id=product_id))

        flash(f'Added to cart.', 'success')
        return redirect(url_for('cart.view'))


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


# Register views with Blueprint
cart_bp.add_url_rule(
    '/cart',
    view_func=CartView.as_view('view'),
    methods=['GET']
)
cart_bp.add_url_rule(
    '/add_to_cart/<string:product_id>',
    view_func=AddToCartView.as_view('add'),
    methods=['POST']
)
cart_bp.add_url_rule(
    '/checkout',
    view_func=CheckoutView.as_view('checkout'),
    methods=['POST']
)
