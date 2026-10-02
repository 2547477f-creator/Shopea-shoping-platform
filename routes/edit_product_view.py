import os
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask.views import MethodView
from services import ProductService, AuthService
from utils import allowed_file

edit_product_bp = Blueprint('edit_product', __name__)


class EditProductView(MethodView):
    """
    คลาสควบคุมการแก้ไขข้อมูลสินค้า (Presentation Controller)
    เชื่อมโยงกับ edit_product.html (เฉพาะเจ้าของสินค้าหรือผู้ดูแลระบบเท่านั้น)
    """

    def get(self, product_id):
        user = AuthService.get_current_user()
        if not user:
            flash('กรุณาเข้าสู่ระบบก่อนดำเนินการ', 'warning')
            return redirect(url_for('auth.login'))

        product = ProductService.get_by_id(product_id)
        if not product.can_be_managed_by(user):
            flash('คุณไม่มีสิทธิ์แก้ไขสินค้านี้ เฉพาะเจ้าของสินค้าหรือผู้ดูแลระบบเท่านั้น', 'danger')
            return redirect(url_for('product.detail', product_id=product.id))

        return render_template('edit_product.html', product=product, user=user)

    def post(self, product_id):
        user = AuthService.get_current_user()
        if not user:
            flash('กรุณาเข้าสู่ระบบก่อนดำเนินการ', 'warning')
            return redirect(url_for('auth.login'))

        name = request.form.get('name', '')
        description = request.form.get('description', '')
        try:
            price = float(request.form.get('price', 0.0))
            stock = int(request.form.get('stock', 0))
        except ValueError:
            flash('ราคาหรือจำนวนสต็อกไม่ถูกต้อง', 'danger')
            product = ProductService.get_by_id(product_id)
            return render_template('edit_product.html', product=product, user=user)

        existing_product = ProductService.get_by_id(product_id)
        image_url = request.form.get('image_url', '').strip() or existing_product.image_url

        file = request.files.get('image_file')
        if file and file.filename and allowed_file(file.filename):
            ext = file.filename.rsplit('.', 1)[1].lower()
            unique_filename = f"{uuid.uuid4().hex}.{ext}"
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], unique_filename)
            file.save(file_path)
            image_url = url_for('static', filename=f"uploads/{unique_filename}")

        product, error = ProductService.update_product(
            product_id, user, name, description, price, stock, image_url
        )
        if error:
            flash(error, 'danger')
            return redirect(url_for('product.detail', product_id=product_id))

        flash('แก้ไขข้อมูลสินค้าสำเร็จเรียบร้อย', 'success')
        return redirect(url_for('product.detail', product_id=product.id))


class DeleteProductView(MethodView):
    """
    คลาสควบคุมการลบสินค้า (Presentation Controller)
    เฉพาะเจ้าของสินค้าหรือผู้ดูแลระบบเท่านั้น
    """

    def post(self, product_id):
        user = AuthService.get_current_user()
        if not user:
            flash('กรุณาเข้าสู่ระบบก่อนดำเนินการ', 'warning')
            return redirect(url_for('auth.login'))

        success, error = ProductService.delete_product(product_id, user)
        if error:
            flash(error, 'danger')
            return redirect(url_for('product.detail', product_id=product_id))

        flash('ลบสินค้าเรียบร้อยแล้ว', 'success')
        return redirect(url_for('product.index'))
