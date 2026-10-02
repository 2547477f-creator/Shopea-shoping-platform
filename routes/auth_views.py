from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask.views import MethodView
from services import AuthService

auth_bp = Blueprint('auth', __name__)


class RegisterView(MethodView):
    """
    คลาสควบคุมหน้าจอและกระบวนการสมัครสมาชิก (Presentation Controller)
    เชื่อมโยงกับ register.html
    """

    def get(self):
        user = AuthService.get_current_user()
        if user:
            return redirect(url_for('product.index'))
        return render_template('register.html')

    def post(self):
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        user, error = AuthService.register(username, password, confirm_password)
        if user:
            flash('สมัครสมาชิกสำเร็จเรียบร้อย กรุณาเข้าสู่ระบบ', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash(error, 'danger')
            return render_template('register.html', username=username)


class LoginView(MethodView):
    """
    คลาสควบคุมหน้าจอและกระบวนการเข้าสู่ระบบ (Presentation Controller)
    เชื่อมโยงกับ login.html
    """

    def get(self):
        user = AuthService.get_current_user()
        if user:
            return redirect(url_for('product.index'))
        return render_template('login.html')

    def post(self):
        username = request.form.get('username', '')
        password = request.form.get('password', '')

        user, error = AuthService.login(username, password)
        if user:
            flash('เข้าสู่ระบบสำเร็จเรียบร้อย', 'success')
            return redirect(url_for('product.index'))
        else:
            flash(error, 'danger')
            return render_template('login.html')


class LogoutView(MethodView):
    """
    คลาสควบคุมการออกจากระบบ (Presentation Controller)
    """

    def get(self):
        AuthService.logout()
        flash('ออกจากระบบเรียบร้อยแล้ว', 'info')
        return redirect(url_for('product.index'))


# ผูกเส้นทาง (Routes) กับ MethodView Classes
auth_bp.add_url_rule('/register', view_func=RegisterView.as_view('register'), methods=['GET', 'POST'])
auth_bp.add_url_rule('/login', view_func=LoginView.as_view('login'), methods=['GET', 'POST'])
auth_bp.add_url_rule('/logout', view_func=LogoutView.as_view('logout'), methods=['GET'])
