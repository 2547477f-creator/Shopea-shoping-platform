from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask.views import MethodView
from services import CartService, AuthService

cart_bp = Blueprint('cart', __name__)


class CartView(MethodView):
    """
    คลาสควบคุมการแสดงผลหน้ารถเข็นสินค้า (Presentation Controller)
    เชื่อมโยงกับ cart.html
    """

    def get(self):
        user = AuthService.get_current_user()
        if not user:
            return redirect(url_for('auth.login'))
        cart = CartService.get_or_create_cart(user)
        return render_template('cart.html', cart=cart, user=user)


class AddToCartView(MethodView):
    """
    คลาสควบคุมการเพิ่มสินค้าเข้าสู่รถเข็น (Presentation Controller)
    """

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
    """
    คลาสควบคุมกระบวนการชำระเงินและสร้างคำสั่งซื้อ (Presentation Controller)
    """

    def post(self):
        user = AuthService.get_current_user()
        if not user:
            return redirect(url_for('auth.login'))

        order, error = CartService.checkout(user)

        if error:
            flash(error, 'danger')
            return redirect(url_for('cart.view'))

        flash('สั่งซื้อสินค้าเรียบร้อยแล้ว', 'success')
        return redirect(url_for('product.index'))


class RemoveFromCartView(MethodView):
    """
    คลาสควบคุมการนำสินค้าออกจากรถเข็น (Presentation Controller)
    """

    def post(self, product_id):
        user = AuthService.get_current_user()
        if not user:
            return redirect(url_for('auth.login'))

        CartService.remove_item(user, product_id)
        flash('ลบสินค้าออกจากรถเข็นแล้ว', 'info')
        return redirect(url_for('cart.view'))


# ผูกเส้นทาง (Routes)
cart_bp.add_url_rule('/cart', view_func=CartView.as_view('view'), methods=['GET'])
cart_bp.add_url_rule('/add_to_cart/<string:product_id>', view_func=AddToCartView.as_view('add'), methods=['POST'])
cart_bp.add_url_rule('/remove_from_cart/<string:product_id>', view_func=RemoveFromCartView.as_view('remove'), methods=['POST'])
cart_bp.add_url_rule('/checkout', view_func=CheckoutView.as_view('checkout'), methods=['POST'])
