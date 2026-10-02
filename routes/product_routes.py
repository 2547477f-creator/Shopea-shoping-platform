from flask import Blueprint
from routes.index_view import IndexView
from routes.product_detail_view import ProductDetailView
from routes.add_product_view import AddProductView
from routes.edit_product_view import EditProductView, DeleteProductView

# สร้าง product_bp เพื่อคง url_for('product.index'), url_for('product.detail') ฯลฯ ไว้ 100%
product_bp = Blueprint('product', __name__)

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
    '/add_product',
    view_func=AddProductView.as_view('add_product'),
    methods=['GET', 'POST']
)
product_bp.add_url_rule(
    '/admin/add_product',
    view_func=AddProductView.as_view('admin_add_product'),
    methods=['GET', 'POST']
)
product_bp.add_url_rule(
    '/product/<string:product_id>/edit',
    view_func=EditProductView.as_view('edit_product'),
    methods=['GET', 'POST']
)
product_bp.add_url_rule(
    '/product/<string:product_id>/delete',
    view_func=DeleteProductView.as_view('delete_product'),
    methods=['POST']
)

__all__ = [
    'product_bp',
    'IndexView',
    'ProductDetailView',
    'AddProductView',
    'EditProductView',
    'DeleteProductView'
]
