from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask.views import MethodView
from services.auth_service import AuthService

auth_bp = Blueprint('auth', __name__)


class LoginView(MethodView):
    """Handles GET and POST for /login."""

    def get(self):
        return render_template('login.html')

    def post(self):
        username = request.form['username']
        password = request.form['password']

        user, error = AuthService.login(username, password)
        if user:
            flash('Logged in successfully.', 'success')
            return redirect(url_for('product.index'))
        else:
            flash(error, 'danger')
            return render_template('login.html')


class LogoutView(MethodView):
    """Handles GET for /logout."""

    def get(self):
        AuthService.logout()
        flash('Logged out.', 'info')
        return redirect(url_for('product.index'))


# Register views with Blueprint
auth_bp.add_url_rule(
    '/login',
    view_func=LoginView.as_view('login'),
    methods=['GET', 'POST']
)
auth_bp.add_url_rule(
    '/logout',
    view_func=LogoutView.as_view('logout'),
    methods=['GET']
)
