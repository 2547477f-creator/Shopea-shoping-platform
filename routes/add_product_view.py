import os
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask.views import MethodView
from services import ProductService, AuthService
from utils import allowed_file

add_product_bp = Blueprint('add_product', __name__)


class AddProductView(MethodView):
    """
    คลาสควบคุมการลงขายสินค้าใหม่ (Presentation Controller)
    เชื่อมโยงกับ add_product.html
    """

    def _require_user(self):
        """ตรวจสอบผู้ใช้งานที่เข้าสู่ระบบ"""
        user = AuthService.get_current_user()
        if not user:
            flash('กรุณาเข้าสู่ระบบก่อนลงขายสินค้า', 'warning')
            return None, redirect(url_for('auth.login'))
        return user, None

    def get(self):
        user, error_redirect = self._require_user()
        if error_redirect:
            return error_redirect
        return render_template('add_product.html', user=user)

    def post(self):
        user, error_redirect = self._require_user()
        if error_redirect:
            return error_redirect

        name = request.form.get('name', '')
        description = request.form.get('description', '')
        try:
            price = float(request.form.get('price', 0.0))
            stock = int(request.form.get('stock', 0))
        except ValueError:
            flash('ราคาหรือจำนวนสต็อกไม่ถูกต้อง', 'danger')
            return render_template('add_product.html', user=user)

        # การจัดการไฟล์รูปภาพ
        image_url = request.form.get('image_url', '').strip()
        file = request.files.get('image_file')
        if file and file.filename and allowed_file(file.filename):
            ext = file.filename.rsplit('.', 1)[1].lower()
            unique_filename = f"{uuid.uuid4().hex}.{ext}"
            file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], unique_filename)
            file.save(file_path)
            image_url = url_for('static', filename=f"uploads/{unique_filename}")
        elif not image_url:
            image_url = 'https://images.unsplash.com/photo-1526170375885-4d8ecf77b99f?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80'

        ProductService.add_product(name, description, price, stock, image_url, seller=user)
        flash('เพิ่มสินค้าลงขายสำเร็จเรียบร้อยแล้ว', 'success')
        return redirect(url_for('product.index'))
