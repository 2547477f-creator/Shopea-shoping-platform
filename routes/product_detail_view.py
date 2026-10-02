from flask import Blueprint, render_template
from flask.views import MethodView
from services import ProductService, AuthService

product_detail_bp = Blueprint('product_detail', __name__)


class ProductDetailView(MethodView):
    """
    คลาสควบคุมหน้ารายละเอียดของสินค้า (Presentation Controller)
    เชื่อมโยงกับ product.html
    """

    def get(self, product_id):
        product = ProductService.get_by_id(product_id)
        user = AuthService.get_current_user()
        can_manage = product.can_be_managed_by(user)
        return render_template('product.html', product=product, user=user, can_manage=can_manage)
