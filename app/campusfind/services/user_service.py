import re

from flask import current_app

from .. import db
from ..models import Role, User
from . import BusinessRuleError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 8


class UserService:
    @staticmethod
    def register(email, name, password, role=Role.MEMBER):
        """FR1: create an account. Self-registration always creates a Member."""
        email = (email or "").strip().lower()
        name = (name or "").strip()

        if not EMAIL_RE.match(email):
            raise BusinessRuleError("Please enter a valid e-mail address.")
        domain = current_app.config.get("CAMPUS_EMAIL_DOMAIN")
        if domain and not email.endswith("@" + domain):
            raise BusinessRuleError(f"Please use your campus e-mail address (@{domain}).")
        if not name:
            raise BusinessRuleError("Please enter your name.")
        if len(password or "") < MIN_PASSWORD:
            raise BusinessRuleError(f"The password must be at least {MIN_PASSWORD} characters.")
        if User.query.filter_by(email=email).first():
            raise BusinessRuleError("An account with this e-mail address already exists.")

        user = User(email=email, name=name, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def authenticate(email, password):
        """Returns the user, or None for a wrong e-mail/password.

        A deactivated account raises BusinessRuleError, but only after the
        password was right, so the message never reveals which accounts exist.
        """
        user = User.query.filter_by(email=(email or "").strip().lower()).first()
        if user and user.check_password(password or ""):
            if not user.active:
                raise BusinessRuleError("This account has been deactivated. Please contact the Lost-and-Found office.")
            return user
        return None

    @staticmethod
    def set_officer_active(acting, target, active):
        """FR12: an officer deactivates or reactivates another officer's account.

        Deactivated accounts keep their history (who approved what) but cannot
        log in. An officer cannot deactivate themselves, so at least one active
        officer always remains.
        """
        if not acting.is_officer:
            raise BusinessRuleError("Only officers can manage officer accounts.")
        if not target.is_officer:
            raise BusinessRuleError("Only officer accounts can be deactivated here.")
        if target.id == acting.id:
            raise BusinessRuleError("You cannot deactivate your own account.")
        if target.active == active:
            raise BusinessRuleError(f"{target.name}'s account is already {'active' if active else 'deactivated'}.")
        target.active = active
        db.session.commit()
