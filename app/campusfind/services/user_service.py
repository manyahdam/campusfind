import re
import secrets

from flask import current_app

from .. import db
from ..models import Role, User
from . import BusinessRuleError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 8
# Temporary passwords avoid look-alike characters (0/O, 1/l/I) so they can be read out loud.
TEMP_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"
TEMP_LENGTH = 10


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

    @staticmethod
    def change_password(user, current, new, confirm):
        """A logged-in user replaces their password (also used after an office reset)."""
        if not user.check_password(current or ""):
            raise BusinessRuleError("Your current password is not correct.")
        if len(new or "") < MIN_PASSWORD:
            raise BusinessRuleError(f"The new password must be at least {MIN_PASSWORD} characters.")
        if new != confirm:
            raise BusinessRuleError("The two new passwords do not match.")
        if new == current:
            raise BusinessRuleError("The new password must be different from the current one.")
        user.set_password(new)
        user.must_change_password = False
        db.session.commit()

    @staticmethod
    def reset_password(officer, email):
        """Forgotten password: the owner comes to the office and shows their campus ID.

        The officer gets a one-time temporary password to hand over in person;
        the user must choose a new password right after logging in with it.
        Officers change their own password the normal way, not with a reset.
        Returns (user, temporary_password).
        """
        if not officer.is_officer:
            raise BusinessRuleError("Only officers can reset passwords.")
        user = User.query.filter_by(email=(email or "").strip().lower()).first()
        if user is None:
            raise BusinessRuleError("There is no account with this e-mail address.")
        if user.id == officer.id:
            raise BusinessRuleError("Use “Change password” for your own account.")
        temp = "".join(secrets.choice(TEMP_ALPHABET) for _ in range(TEMP_LENGTH))
        user.set_password(temp)
        user.must_change_password = True
        db.session.commit()
        return user, temp
