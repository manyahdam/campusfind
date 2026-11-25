"""Presentation layer: Officer-only pages."""
from flask import Blueprint, flash, g, redirect, render_template, url_for

from . import db
from .auth import officer_required
from .models import Claim, ClaimStatus, Item, ItemStatus
from .services import BusinessRuleError
from .services.item_service import ItemService

bp = Blueprint("officer", __name__, url_prefix="/officer")


@bp.route("/")
@officer_required
def dashboard():
    to_confirm = Item.query.filter_by(status=ItemStatus.REPORTED).order_by(Item.reported_at).all()
    expired = Item.query.filter_by(status=ItemStatus.EXPIRED).order_by(Item.date_found).all()
    pending_claims = Claim.query.filter_by(status=ClaimStatus.PENDING).count()
    return render_template("officer/dashboard.html", to_confirm=to_confirm, expired=expired,
                           pending_claims=pending_claims)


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
