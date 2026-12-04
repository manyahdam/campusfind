"""Presentation layer: login, registration, and the role-check decorators."""
import functools

from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for

from . import db
from .services import BusinessRuleError
from .services.user_service import UserService
from .models import User

bp = Blueprint("auth", __name__)


@bp.before_app_request
def load_user():
    uid = session.get("user_id")
    g.user = db.session.get(User, uid) if uid else None
    if g.user is not None and not g.user.active:
        # Deactivated while logged in: end the session at the next click.
        session.clear()
        g.user = None


# Pages a user with a temporary password may still open.
_TEMP_PASSWORD_ALLOWED = {"auth.change_password", "auth.logout", "static"}


@bp.before_app_request
def force_password_change():
    """After an office reset, the temporary password only opens the change-password page."""
    if g.user is not None and g.user.must_change_password and request.endpoint not in _TEMP_PASSWORD_ALLOWED:
        flash("You are using a temporary password. Please choose a new one.", "info")
        return redirect(url_for("auth.change_password"))


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please log in first.", "info")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def officer_required(view):
    """Officer-only pages answer 403 to everyone else (NFR2)."""
    @functools.wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not g.user.is_officer:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        try:
            user = UserService.register(request.form.get("email"), request.form.get("name"),
                                        request.form.get("password"))
        except BusinessRuleError as e:
            flash(str(e), "error")
            return render_template("auth/register.html", form=request.form), 400
        session.clear()
        session["user_id"] = user.id
        flash(f"Welcome to CampusFind, {user.name}!", "success")
        return redirect(url_for("items.search"))
    return render_template("auth/register.html", form={})


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            user = UserService.authenticate(request.form.get("email"), request.form.get("password"))
        except BusinessRuleError as e:
            flash(str(e), "error")
            return render_template("auth/login.html", form=request.form), 403
        if user is None:
            flash("Wrong e-mail address or password.", "error")
            return render_template("auth/login.html", form=request.form), 401
        session.clear()
        session["user_id"] = user.id
        nxt = request.args.get("next", "")
        # Only follow local redirects (prevents open-redirect abuse).
        if not nxt.startswith("/") or nxt.startswith("//"):
            nxt = url_for("items.search")
        return redirect(nxt)
    return render_template("auth/login.html", form={})


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/account/password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        f = request.form
        from_settings = f.get("from") == "settings"
        try:
            UserService.change_password(g.user, f.get("current"), f.get("new"), f.get("confirm"))
        except BusinessRuleError as e:
            flash(str(e), "error")
            if from_settings:
                return render_template("auth/settings.html"), 400
            return render_template("auth/change_password.html"), 400
        flash("Your password has been changed.", "success")
        return redirect(url_for("auth.settings" if from_settings else "items.search"))
    return render_template("auth/change_password.html")


@bp.route("/account")
@login_required
def settings():
    """Account details, password, appearance (light/dark) and log out in one place."""
    return render_template("auth/settings.html")
