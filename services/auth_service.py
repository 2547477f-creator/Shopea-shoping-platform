from flask import session
from models import User
from mongoengine.errors import DoesNotExist, ValidationError


class AuthService:
    """Application Service for managing authentication workflows."""

    @staticmethod
    def get_current_user() -> User:
        """Return the currently logged-in User domain object, or None."""
        if 'user_id' in session:
            try:
                return User.objects.get(id=session['user_id'])
            except (DoesNotExist, ValidationError):
                session.pop('user_id', None)
                return None
        return None

    @staticmethod
    def login(username: str, password: str) -> tuple:
        """
        Attempt to log in a user.

        Returns:
            (User, None)  — on success
            (None, str)   — on failure, with error message
        """
        user = User.objects(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = str(user.id)
            return user, None
        return None, 'Invalid username or password.'

    @staticmethod
    def logout() -> None:
        """Remove the current user from session."""
        session.pop('user_id', None)

    @staticmethod
    def is_admin(user: User) -> bool:
        """Delegate role check to User domain object."""
        return user is not None and user.is_admin()
