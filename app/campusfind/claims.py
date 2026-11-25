"""Presentation layer: claim routes (":ClaimRoutes" in the sequence diagram, Figure 4.4)."""
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for

from . import db
from .auth import login_required, officer_required
from .models import Claim, ClaimStatus, Item, utcnow
from .services import BusinessRuleError
from .services.claim_service import ClaimService

bp = Blueprint("claims", __name__)


@bp.route("/items/<int:item_id>/claim", methods=["POST"])
@login_required
def submit(item_id):
    item = db.get_or_404(Item, item_id)
    try:
        ClaimService.submit_claim(g.user, item, request.form.get("description"))
        flash("Your claim was sent. An officer will compare it with the item and decide. "
              "You can follow it on your dashboard.", "success")
    except BusinessRuleError as e:
        flash(str(e), "error")
    return redirect(url_for("items.detail", item_id=item.id))


@bp.route("/officer/claims")
@officer_required
def pending():
    """Pending claims grouped by item, shown next to the item's private detail."""
    claims = (Claim.query.filter_by(status=ClaimStatus.PENDING)
              .order_by(Claim.item_id, Claim.created_at).all())
    by_item = {}
    for c in claims:
        by_item.setdefault(c.item, []).append(c)
    return render_template("officer/claims.html", by_item=by_item)


@bp.route("/officer/claims/<int:claim_id>/approve", methods=["POST"])
@officer_required
def approve(claim_id):
    claim = db.get_or_404(Claim, claim_id)
    try:
        ClaimService.approve(g.user, claim)
        flash(f"Claim approved. {claim.claimant.name} can now collect “{claim.item.title}”.", "success")
    except BusinessRuleError as e:
        flash(str(e), "error")
    return redirect(url_for("claims.pending"))


@bp.route("/officer/pickups")
@officer_required
def pickups():
    """Approved claims waiting for the owner to come to the office."""
    waiting = (Claim.query.filter(Claim.status == ClaimStatus.APPROVED, Claim.collected_at.is_(None))
               .order_by(Claim.decided_at).all())
    return render_template("officer/pickups.html", waiting=waiting, now=utcnow(),
                           pickup_days=current_app.config["PICKUP_DAYS"])


@bp.route("/officer/claims/<int:claim_id>/collect", methods=["POST"])
@officer_required
def collect(claim_id):
    claim = db.get_or_404(Claim, claim_id)
    try:
        ClaimService.record_collection(g.user, claim, id_checked=request.form.get("id_checked") == "yes")
        flash(f"“{claim.item.title}” handed over to {claim.claimant.name}. Item closed.", "success")
    except BusinessRuleError as e:
        flash(str(e), "error")
    return redirect(url_for("claims.pickups"))


@bp.route("/officer/claims/<int:claim_id>/reject", methods=["POST"])
@officer_required
def reject(claim_id):
    claim = db.get_or_404(Claim, claim_id)
    try:
        ClaimService.reject(g.user, claim, request.form.get("reason"))
        flash("Claim rejected.", "success")
    except BusinessRuleError as e:
        flash(str(e), "error")
    return redirect(url_for("claims.pending"))
