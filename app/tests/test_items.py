"""Unit tests for ItemService and the item state machine (business layer)."""
from datetime import date, timedelta

import pytest

from campusfind.models import ALLOWED_TRANSITIONS, Category, Item, ItemStatus, utcnow
from campusfind.services import BusinessRuleError
from campusfind.services.item_service import ItemService


def report(user, **overrides):
    data = dict(title="Black wallet", category=Category.WALLET_CARD, description="Leather",
                location_found="Cafeteria", date_found=date.today(), private_detail="Initials A.Y.")
    data.update(overrides)
    return ItemService.report_item(user, **data)


def test_member_report_starts_as_reported(member):
    item = report(member)
    assert item.status == ItemStatus.REPORTED
    assert item.events[0].to_status == ItemStatus.REPORTED


def test_officer_report_is_available_immediately(officer):
    item = report(officer)
    assert item.status == ItemStatus.AVAILABLE
    assert item.available_since is not None


def test_future_date_is_rejected_BR8(member):
    with pytest.raises(BusinessRuleError, match="future"):
        report(member, date_found=date.today() + timedelta(days=1))
    assert Item.query.count() == 0


def test_today_is_accepted_boundary_BR8(member):
    assert report(member, date_found=date.today()).date_found == date.today()


def test_private_detail_is_required(member):
    with pytest.raises(BusinessRuleError):
        report(member, private_detail="   ")


def test_confirm_receipt_makes_item_available(member, officer):
    item = report(member)
    ItemService.confirm_receipt(officer, item)
    assert item.status == ItemStatus.AVAILABLE
    assert [e.to_status for e in item.events] == [ItemStatus.REPORTED, ItemStatus.AVAILABLE]
    assert item.events[-1].actor == officer


def test_member_cannot_confirm_receipt(member):
    item = report(member)
    with pytest.raises(BusinessRuleError):
        ItemService.confirm_receipt(member, item)


@pytest.mark.parametrize("start", list(ItemStatus))
def test_state_machine_rejects_every_illegal_transition(member, start):
    """NFR5: only transitions in the table are possible."""
    from campusfind.models import InvalidTransition
    item = report(member)
    for target in ItemStatus:
        item.status = start
        if target in ALLOWED_TRANSITIONS[start]:
            item.change_status(target, by=member)
            assert item.status == target
        else:
            with pytest.raises(InvalidTransition):
                item.change_status(target, by=member)


def test_search_only_shows_public_items(member, officer):
    hidden = report(member, title="Hidden wallet")       # REPORTED: not yet in the office
    visible = report(officer, title="Visible wallet")    # AVAILABLE
    results = ItemService.search("wallet")
    assert visible in results and hidden not in results


def test_search_filters(officer):
    report(officer, title="Keys", category=Category.KEYS, location_found="Parking lot",
           date_found=date.today() - timedelta(days=10))
    report(officer, title="Phone", category=Category.ELECTRONICS, location_found="Library")
    assert [i.title for i in ItemService.search(category=Category.KEYS)] == ["Keys"]
    assert [i.title for i in ItemService.search(location="libr")] == ["Phone"]
    assert [i.title for i in ItemService.search(date_from=date.today() - timedelta(days=2))] == ["Phone"]


def test_expiry_after_retention_period_BR5(officer):
    old = report(officer, title="Old umbrella")
    new = report(officer, title="New umbrella")
    old.available_since = utcnow() - timedelta(days=31)
    new.available_since = utcnow() - timedelta(days=29)
    assert ItemService.expire_old_items() == 1
    assert old.status == ItemStatus.EXPIRED and new.status == ItemStatus.AVAILABLE
    assert old.events[-1].actor is None  # done by the system


def test_expiry_skips_items_with_pending_claim_E2(officer):
    item = report(officer)
    item.available_since = utcnow() - timedelta(days=40)
    item.change_status(ItemStatus.CLAIM_PENDING, by=officer)
    assert ItemService.expire_old_items() == 0
    assert item.status == ItemStatus.CLAIM_PENDING
