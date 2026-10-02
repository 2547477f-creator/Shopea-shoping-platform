from flask import Blueprint, render_template, request
from flask.views import MethodView
from services import ProductService, AuthService

index_bp = Blueprint('index', __name__)


class IndexView(MethodView):
    """
    คลาสควบคุมหน้าแรกของร้านค้าและการค้นหาสินค้า (Presentation Controller)
    เชื่อมโยงกับ index.html
    """

    def get(self):
        query = request.args.get('q')
        if query:
            products = ProductService.search(query)
        else:
            products = ProductService.get_all()
        user = AuthService.get_current_user()
        return render_template('index.html', products=products, user=user)
