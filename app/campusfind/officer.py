"""Presentation layer: Officer-only pages."""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from . import db
from .auth import officer_required
from .models import Claim, ClaimStatus, Item, ItemStatus, Role, User
from .services import BusinessRuleError
from .services.item_service import ItemService
from .services.maintenance import MaintenanceService
from .services.user_service import UserService

bp = Blueprint("officer", __name__, url_prefix="/officer")


@bp.route("/")
@officer_required
def dashboard():
    to_confirm = Item.query.filter_by(status=ItemStatus.REPORTED).order_by(Item.reported_at).all()
    expired = Item.query.filter_by(status=ItemStatus.EXPIRED).order_by(Item.date_found).all()
    pending_claims = Claim.query.filter_by(status=ClaimStatus.PENDING).count()
    pickups = Claim.query.filter(Claim.status == ClaimStatus.APPROVED, Claim.collected_at.is_(None)).count()
    return render_template("officer/dashboard.html", to_confirm=to_confirm, expired=expired,
                           pending_claims=pending_claims, pickups=pickups,
                           last_job=MaintenanceService.last_run())


@bp.route("/maintenance", methods=["POST"])
@officer_required
def maintenance():
    """Same as the daily `flask maintenance` job; handy for the demo."""
    lapsed, expired = MaintenanceService.run()
    flash(f"Maintenance done: {lapsed} approval(s) lapsed, {expired} item(s) expired.", "info")
    return redirect(url_for("officer.dashboard"))


@bp.route("/users", methods=["GET", "POST"])
@officer_required
def users():
    """FR12: officers create other officer accounts (no self-registration as officer)."""
    form = {}
    if request.method == "POST":
        form = request.form
        try:
            new = UserService.register(form.get("email"), form.get("name"), form.get("password"), role=Role.OFFICER)
            flash(f"Officer account created for {new.name}. Give them the password in person.", "success")
            return redirect(url_for("officer.users"))
        except BusinessRuleError as e:
            flash(str(e), "error")
    officers = User.query.filter_by(role=Role.OFFICER).order_by(User.name).all()
    return render_template("officer/users.html", officers=officers, form=form)


@bp.route("/password-reset", methods=["POST"])
@officer_required
def password_reset():
    """Forgotten password: after checking the campus ID, give a one-time password.

    The page is rendered directly (no redirect + flash), so the temporary
    password is never stored in the session cookie.
    """
    reset = None
    try:
        user, temp = UserService.reset_password(g.user, request.form.get("email"))
        reset = {"name": user.name, "email": user.email, "password": temp}
    except BusinessRuleError as e:
        flash(str(e), "error")
    officers = User.query.filter_by(role=Role.OFFICER).order_by(User.name).all()
    return render_template("officer/users.html", officers=officers, form={}, reset=reset)


@bp.route("/users/<int:user_id>/active", methods=["POST"])
@officer_required
def set_active(user_id):
    """FR12: deactivate or reactivate an officer account."""
    target = db.get_or_404(User, user_id)
    active = request.form.get("active") == "1"
    try:
        UserService.set_officer_active(g.user, target, active)
        flash(f"{target.name}'s account is now {'active' if active else 'deactivated'}.", "success")
    except BusinessRuleError as e:
        flash(str(e), "error")
    return redirect(url_for("officer.users"))


@bp.route("/items/<int:item_id>/confirm", methods=["POST"])
@officer_required
def confirm(item_id):
    item = db.get_or_404(Item, item_id)
    try:
        ItemService.confirm_receipt(g.user, item)
        flash(f"“{item.title}” is now available for claims.", "success")
    except BusinessRuleError as e:
        flash(str(e), "error")
    return redirect(url_for("officer.dashboard"))
