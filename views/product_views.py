from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask.views import MethodView
from services.auth_service import AuthService
from services.product_service import ProductService

product_bp = Blueprint('product', __name__)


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
        return render_template('product.html', product=product, user=user)


class AddProductView(MethodView):
    """Handles GET and POST for /admin/add_product — admin only."""

    def _require_admin(self):
        """Return the admin user or None if unauthorized."""
        user = AuthService.get_current_user()
        if not AuthService.is_admin(user):
            flash('Admin access required.', 'danger')
            return None, redirect(url_for('product.index'))
        return user, None

    def get(self):
        user, error_redirect = self._require_admin()
        if error_redirect:
            return error_redirect
        return render_template('add_product.html', user=user)

    def post(self):
        user, error_redirect = self._require_admin()
        if error_redirect:
            return error_redirect

        name = request.form['name']
        description = request.form['description']
        price = float(request.form['price'])
        stock = int(request.form['stock'])
        image_url = request.form['image_url']

        ProductService.add_product(name, description, price, stock, image_url)
        flash('Product added successfully.', 'success')
        return redirect(url_for('product.index'))


# Register views with Blueprint
product_bp.add_url_rule(
    '/',
    view_func=IndexView.as_view('index'),
    methods=['GET']
)
product_bp.add_url_rule(
    '/product/<string:product_id>',
    view_func=ProductDetailView.as_view('detail'),
    methods=['GET']
)
product_bp.add_url_rule(
    '/admin/add_product',
    view_func=AddProductView.as_view('add_product'),
    methods=['GET', 'POST']
)
