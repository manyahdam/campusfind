"""ClaimService — every rule about claims lives here (report Sections 2.6 and 5.3)."""
from datetime import timedelta

from flask import current_app
from sqlalchemy import update

from .. import db
from ..models import Claim, ClaimStatus, ItemStatus, utcnow
from . import BusinessRuleError

MIN_DESCRIPTION = 10


class ClaimService:
    @staticmethod
    def submit_claim(member, item, description):
        """FR6 / US1: a member claims an item they recognise."""
        description = (description or "").strip()

        if not item.is_claimable():
            raise BusinessRuleError("This item cannot be claimed at the moment.")
        if item.reporter_id == member.id:  # BR2
            raise BusinessRuleError("You cannot claim an item you reported yourself.")
        if Claim.query.filter_by(item_id=item.id, claimant_id=member.id).first():  # BR3
            raise BusinessRuleError("You have already claimed this item.")
        limit = current_app.config["MAX_PENDING_CLAIMS"]
        pending = Claim.query.filter_by(claimant_id=member.id, status=ClaimStatus.PENDING).count()
        if pending >= limit:  # BR4
            raise BusinessRuleError(f"You already have {limit} pending claims. "
                                    "Please wait until one of them is decided.")
        if len(description) < MIN_DESCRIPTION:
            raise BusinessRuleError(f"Please describe the item in at least {MIN_DESCRIPTION} characters, "
                                    "including something only the owner would know.")

        claim = Claim(item=item, claimant=member, description=description, status=ClaimStatus.PENDING)
        db.session.add(claim)
        if item.status == ItemStatus.AVAILABLE:
            item.change_status(ItemStatus.CLAIM_PENDING, by=member, note="First claim submitted")
        db.session.commit()
        return claim

    @staticmethod
    def approve(officer, claim):
        """FR7 / US2: approve one claim; all competing claims are rejected (BR1).

        Everything happens in one transaction (sequence diagram, steps 6-9).
        """
        ClaimService._check_can_decide(officer, claim)
        item = claim.item
        now = utcnow()

        # Conditional update: only succeeds if the claim is *still* pending.
        # If two officers click "Approve" at the same moment, the second one
        # updates 0 rows and gets an error instead of a second approval.
        result = db.session.execute(
            update(Claim)
            .where(Claim.id == claim.id, Claim.status == ClaimStatus.PENDING)
            .values(status=ClaimStatus.APPROVED, decided_by_id=officer.id, decided_at=now)
        )
        if result.rowcount != 1:
            db.session.rollback()
            raise BusinessRuleError("This claim has already been decided by someone else.")
        db.session.refresh(claim)

        for other in item.claims:
            if other.id != claim.id and other.status == ClaimStatus.PENDING:
                other.status = ClaimStatus.REJECTED
                other.reason = "Another claim for this item was approved."
                other.decided_by = officer
                other.decided_at = now

        item.change_status(ItemStatus.AWAITING_PICKUP, by=officer,
                           note=f"Claim #{claim.id} by {claim.claimant.name} approved")
        db.session.commit()

    @staticmethod
    def reject(officer, claim, reason):
        """FR7 / alternate flow A1: reject with a reason the claimant will see."""
        reason = (reason or "").strip()
        if not reason:
            raise BusinessRuleError("Please give a reason for the rejection.")
        ClaimService._check_can_decide(officer, claim)

        claim.status = ClaimStatus.REJECTED
        claim.reason = reason
        claim.decided_by = officer
        claim.decided_at = utcnow()

        item = claim.item
        still_pending = any(c.status == ClaimStatus.PENDING for c in item.claims)
        if not still_pending and item.status == ItemStatus.CLAIM_PENDING:
            ClaimService._back_to_available(item, officer, "All claims rejected")
        db.session.commit()

    @staticmethod
    def record_collection(officer, claim, id_checked):
        """FR8 / BR7: hand the item over after checking the claimant's campus ID."""
        if not officer.is_officer:
            raise BusinessRuleError("Only officers can record a collection.")
        if claim.claimant_id == officer.id:  # BR9
            raise BusinessRuleError("You cannot hand an item over to yourself. Ask another officer.")
        if claim.status != ClaimStatus.APPROVED or claim.collected_at is not None:
            raise BusinessRuleError("Only an approved, not yet collected claim can be handed over.")
        if not id_checked:  # BR7, exception flow E4
            raise BusinessRuleError("Check the claimant's campus ID card before handing the item over.")

        claim.collected_at = utcnow()
        claim.item.change_status(ItemStatus.COLLECTED, by=officer,
                                 note=f"Handed over to {claim.claimant.name} (ID checked)")
        db.session.commit()

    @staticmethod
    def lapse_uncollected(now=None):
        """BR6 / exception flow E3: approvals not collected within the pickup period lapse.

        The item becomes Available again so other owners can claim it.
        Returns the number of lapsed claims.
        """
        now = now or utcnow()
        days = current_app.config["PICKUP_DAYS"]
        cutoff = now - timedelta(days=days)
        overdue = Claim.query.filter(Claim.status == ClaimStatus.APPROVED,
                                     Claim.collected_at.is_(None),
                                     Claim.decided_at < cutoff).all()
        for claim in overdue:
            claim.status = ClaimStatus.LAPSED
            claim.reason = f"Not collected within {days} days."
            ClaimService._back_to_available(claim.item, None, f"Claim #{claim.id} lapsed (BR6)")
        db.session.commit()
        return len(overdue)

    @staticmethod
    def _back_to_available(item, actor, note):
        """An item returning to the shelf restarts its 30-day retention clock (BR5),
        so an owner who comes later still gets a fair chance to find it."""
        item.change_status(ItemStatus.AVAILABLE, by=actor, note=note)
        item.available_since = utcnow()

    @staticmethod
    def _check_can_decide(officer, claim):
        if not officer.is_officer:  # BR7
            raise BusinessRuleError("Only officers can decide claims.")
        if claim.claimant_id == officer.id:  # BR9: separation of duties
            raise BusinessRuleError("You cannot decide your own claim. Ask another officer.")
        if claim.status != ClaimStatus.PENDING:
            raise BusinessRuleError("This claim has already been decided.")
