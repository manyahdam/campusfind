"""Tests for ClaimService (BR1-BR4, BR7, BR9) and the claim web flow."""
from datetime import date

import pytest

from campusfind.models import Category, Claim, ClaimStatus, ItemStatus, Role
from campusfind.services import BusinessRuleError
from campusfind.services.claim_service import ClaimService
from campusfind.services.item_service import ItemService
from campusfind.services.user_service import UserService
from tests.conftest import login

DESC = "Black leather, library card inside with my initials"


def available_item(officer, title="Black wallet"):
    return ItemService.report_item(officer, title=title, category=Category.WALLET_CARD, description="",
                                   location_found="Cafeteria", date_found=date.today(),
                                   private_detail="Initials A.Y.")


# ---------- submitting (US1) ----------

def test_submit_claim_makes_item_claim_pending(officer, member):
    item = available_item(officer)
    claim = ClaimService.submit_claim(member, item, DESC)
    assert claim.status == ClaimStatus.PENDING
    assert item.status == ItemStatus.CLAIM_PENDING


def test_cannot_claim_own_item_BR2(member, officer):
    item = available_item(officer)
    with pytest.raises(BusinessRuleError, match="reported yourself"):
        ClaimService.submit_claim(officer, item, DESC)


def test_cannot_claim_twice_BR3(officer, member):
    item = available_item(officer)
    ClaimService.submit_claim(member, item, DESC)
    with pytest.raises(BusinessRuleError, match="already claimed"):
        ClaimService.submit_claim(member, item, DESC)


def test_cannot_reclaim_after_rejection_BR3(officer, member):
    item = available_item(officer)
    claim = ClaimService.submit_claim(member, item, DESC)
    ClaimService.reject(officer, claim, "Detail does not match")
    with pytest.raises(BusinessRuleError, match="already claimed"):
        ClaimService.submit_claim(member, item, DESC)


def test_pending_claim_limit_boundary_BR4(officer, member):
    items = [available_item(officer, f"Item {i}") for i in range(4)]
    for item in items[:3]:                         # 3 pending claims: allowed (boundary)
        ClaimService.submit_claim(member, item, DESC)
    with pytest.raises(BusinessRuleError, match="3 pending"):   # 4th: refused
        ClaimService.submit_claim(member, items[3], DESC)


def test_description_minimum_length(officer, member):
    item = available_item(officer)
    with pytest.raises(BusinessRuleError):
        ClaimService.submit_claim(member, item, "my wallet")   # 9 characters
    ClaimService.submit_claim(member, item, "my wallet!")      # 10 characters: boundary OK


def test_cannot_claim_unconfirmed_item(member, other_member):
    item = ItemService.report_item(other_member, title="Keys", category=Category.KEYS, description="",
                                   location_found="Gate", date_found=date.today(), private_detail="x")
    with pytest.raises(BusinessRuleError, match="cannot be claimed"):
        ClaimService.submit_claim(member, item, DESC)


# ---------- deciding (US2) ----------

def test_approve_rejects_competing_claims_BR1(officer, member, other_member):
    item = available_item(officer)
    a = ClaimService.submit_claim(member, item, DESC)
    b = ClaimService.submit_claim(other_member, item, "It is mine, it has a red stripe")
    ClaimService.approve(officer, a)
    assert a.status == ClaimStatus.APPROVED and a.decided_by == officer
    assert b.status == ClaimStatus.REJECTED and "Another claim" in b.reason
    assert item.status == ItemStatus.AWAITING_PICKUP
    assert sum(c.status == ClaimStatus.APPROVED for c in item.claims) == 1


def test_cannot_approve_already_decided_claim(officer, member, other_member):
    item = available_item(officer)
    a = ClaimService.submit_claim(member, item, DESC)
    b = ClaimService.submit_claim(other_member, item, "It is mine, it has a red stripe")
    ClaimService.approve(officer, a)
    with pytest.raises(BusinessRuleError, match="already been decided"):
        ClaimService.approve(officer, b)
    assert item.status == ItemStatus.AWAITING_PICKUP


def test_reject_requires_reason(officer, member):
    claim = ClaimService.submit_claim(member, available_item(officer), DESC)
    with pytest.raises(BusinessRuleError, match="reason"):
        ClaimService.reject(officer, claim, "  ")
    assert claim.status == ClaimStatus.PENDING


def test_reject_last_claim_makes_item_available_again_A1(officer, member, other_member):
    item = available_item(officer)
    a = ClaimService.submit_claim(member, item, DESC)
    b = ClaimService.submit_claim(other_member, item, "It is mine, it has a red stripe")
    ClaimService.reject(officer, a, "Wrong colour")
    assert item.status == ItemStatus.CLAIM_PENDING        # b is still pending
    ClaimService.reject(officer, b, "No matching detail")
    assert item.status == ItemStatus.AVAILABLE


def test_member_cannot_decide_BR7(officer, member, other_member):
    claim = ClaimService.submit_claim(member, available_item(officer), DESC)
    with pytest.raises(BusinessRuleError, match="Only officers"):
        ClaimService.approve(other_member, claim)


def test_officer_cannot_decide_own_claim_BR9(app, officer):
    second = UserService.register("second@campus.edu", "Second Officer", "password1", role=Role.OFFICER)
    claim = ClaimService.submit_claim(officer, available_item(second), DESC)
    with pytest.raises(BusinessRuleError, match="your own claim"):
        ClaimService.approve(officer, claim)
    ClaimService.approve(second, claim)   # a different officer may
    assert claim.status == ClaimStatus.APPROVED


# ---------- through the web ----------

def test_claim_flow_over_http(client, officer, member):
    item = available_item(officer)
    login(client, member)
    r = client.post(f"/items/{item.id}/claim", data={"description": DESC}, follow_redirects=True)
    assert b"Your claim was sent" in r.data
    claim = Claim.query.one()

    assert client.post(f"/officer/claims/{claim.id}/approve").status_code == 403   # NFR2

    login(client, officer)
    page = client.get("/officer/claims").data
    assert DESC.encode() in page and b"Initials A.Y." in page   # side by side for comparison
    client.post(f"/officer/claims/{claim.id}/approve")
    assert claim.status == ClaimStatus.APPROVED

    login(client, member)
    dash = client.get("/dashboard").data
    assert b"Approved" in dash and b"campus ID" in dash
    assert b"Initials A.Y." not in client.get(f"/items/{item.id}").data   # NFR3 still holds


def test_rejection_reason_shown_to_claimant(client, officer, member):
    item = available_item(officer)
    claim = ClaimService.submit_claim(member, item, DESC)
    login(client, officer)
    client.post(f"/officer/claims/{claim.id}/reject", data={"reason": "The initials do not match"})
    login(client, member)
    assert b"The initials do not match" in client.get("/dashboard").data
