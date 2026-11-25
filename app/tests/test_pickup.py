"""Increment 3: collection (FR8, BR7), pickup lapse (BR6), officer accounts (FR12), maintenance."""
from datetime import date, timedelta

import pytest

from campusfind.models import Category, ClaimStatus, ItemStatus, Role, User, utcnow
from campusfind.services import BusinessRuleError
from campusfind.services.claim_service import ClaimService
from campusfind.services.item_service import ItemService
from tests.conftest import login

DESC = "Black leather, library card inside with my initials"


def approved_claim(officer, member):
    item = ItemService.report_item(officer, title="Wallet", category=Category.WALLET_CARD, description="",
                                   location_found="Cafeteria", date_found=date.today(), private_detail="A.Y.")
    claim = ClaimService.submit_claim(member, item, DESC)
    ClaimService.approve(officer, claim)
    return claim


# ---------- collection ----------

def test_record_collection_closes_item(officer, member):
    claim = approved_claim(officer, member)
    ClaimService.record_collection(officer, claim, id_checked=True)
    assert claim.item.status == ItemStatus.COLLECTED
    assert claim.collected_at is not None
    assert "ID checked" in claim.item.events[-1].note


def test_collection_requires_id_check_BR7_E4(officer, member):
    claim = approved_claim(officer, member)
    with pytest.raises(BusinessRuleError, match="campus ID"):
        ClaimService.record_collection(officer, claim, id_checked=False)
    assert claim.item.status == ItemStatus.AWAITING_PICKUP


def test_cannot_collect_pending_claim(officer, member):
    item = ItemService.report_item(officer, title="Keys", category=Category.KEYS, description="",
                                   location_found="Gate", date_found=date.today(), private_detail="x")
    claim = ClaimService.submit_claim(member, item, DESC)
    with pytest.raises(BusinessRuleError, match="approved"):
        ClaimService.record_collection(officer, claim, id_checked=True)


def test_cannot_collect_twice(officer, member):
    claim = approved_claim(officer, member)
    ClaimService.record_collection(officer, claim, id_checked=True)
    with pytest.raises(BusinessRuleError):
        ClaimService.record_collection(officer, claim, id_checked=True)


# ---------- lapse (BR6) ----------

def test_approval_lapses_after_pickup_period_E3(officer, member):
    claim = approved_claim(officer, member)
    claim.decided_at = utcnow() - timedelta(days=7, minutes=1)
    assert ClaimService.lapse_uncollected() == 1
    assert claim.status == ClaimStatus.LAPSED
    assert claim.item.status == ItemStatus.AVAILABLE
    assert claim.item.events[-1].actor is None   # done by the system job


def test_approval_kept_just_inside_pickup_period_boundary(officer, member):
    claim = approved_claim(officer, member)
    claim.decided_at = utcnow() - timedelta(days=6, hours=23)
    assert ClaimService.lapse_uncollected() == 0
    assert claim.status == ClaimStatus.APPROVED


def test_lapsed_item_gets_fresh_retention_period(officer, member):
    claim = approved_claim(officer, member)
    claim.item.available_since = utcnow() - timedelta(days=40)
    claim.decided_at = utcnow() - timedelta(days=8)
    ClaimService.lapse_uncollected()
    assert ItemService.expire_old_items() == 0          # clock restarted, not expired at once
    assert claim.item.status == ItemStatus.AVAILABLE


def test_maintenance_cli(app, officer, member):
    claim = approved_claim(officer, member)
    claim.decided_at = utcnow() - timedelta(days=10)
    result = app.test_cli_runner().invoke(args=["maintenance"])
    assert "Lapsed 1 approval(s)" in result.output


# ---------- web ----------

def test_pickup_flow_over_http(client, officer, member):
    claim = approved_claim(officer, member)
    login(client, officer)
    page = client.get("/officer/pickups").data
    assert b"Wallet" in page and b"days left" in page
    r = client.post(f"/officer/claims/{claim.id}/collect", data={}, follow_redirects=True)
    assert b"campus ID" in r.data and claim.collected_at is None          # checkbox not ticked
    client.post(f"/officer/claims/{claim.id}/collect", data={"id_checked": "yes"})
    assert claim.item.status == ItemStatus.COLLECTED

    login(client, member)
    assert b"Collected on" in client.get("/dashboard").data


def test_officer_creates_officer_FR12(client, officer, member):
    login(client, officer)
    client.post("/officer/users", data={"name": "New Officer", "email": "new@campus.edu", "password": "password1"})
    assert User.query.filter_by(email="new@campus.edu").one().role == Role.OFFICER

    login(client, member)
    assert client.get("/officer/users").status_code == 403
    assert client.post("/officer/users", data={"name": "X", "email": "x@campus.edu",
                                               "password": "password1"}).status_code == 403
    assert User.query.filter_by(email="x@campus.edu").first() is None
