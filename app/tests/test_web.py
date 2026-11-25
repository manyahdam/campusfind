"""Integration tests through HTTP (presentation + business + data layers)."""
from datetime import date

from campusfind.models import Item, ItemStatus, User
from tests.conftest import login


def test_register_and_duplicate_email(client):
    r = client.post("/register", data={"email": "New@Campus.edu", "name": "New", "password": "longenough"})
    assert r.status_code == 302
    assert User.query.filter_by(email="new@campus.edu").one().is_officer is False  # always Member
    client.post("/logout")
    r = client.post("/register", data={"email": "new@campus.edu", "name": "X", "password": "longenough"})
    assert r.status_code == 400 and b"already exists" in r.data


def test_short_password_rejected(client):
    r = client.post("/register", data={"email": "a@campus.edu", "name": "A", "password": "short"})
    assert r.status_code == 400 and User.query.count() == 0


def test_login_wrong_password(client, member):
    r = client.post("/login", data={"email": "ayse@campus.edu", "password": "wrong-pass"})
    assert r.status_code == 401


def test_pages_require_login(client):
    r = client.get("/items")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_officer_pages_forbidden_for_members_NFR2(client, member):
    login(client, member)
    assert client.get("/officer/").status_code == 403
    assert client.post("/officer/items/1/confirm").status_code == 403


def test_report_then_officer_confirms(client, member, officer):
    login(client, member)
    r = client.post("/items/new", data={
        "title": "Blue umbrella", "category": "OTHER", "location_found": "Gate 2",
        "date_found": date.today().isoformat(), "private_detail": "Broken spoke", "description": "",
    })
    assert r.status_code == 302
    item = Item.query.one()
    assert item.status == ItemStatus.REPORTED

    login(client, officer)
    assert b"Blue umbrella" in client.get("/officer/").data
    client.post(f"/officer/items/{item.id}/confirm")
    assert item.status == ItemStatus.AVAILABLE


def test_private_detail_never_shown_to_members_NFR3(client, member, officer):
    login(client, officer)
    client.post("/items/new", data={
        "title": "AirPods case", "category": "ELECTRONICS", "location_found": "Library",
        "date_found": date.today().isoformat(), "private_detail": "SECRET-SCRATCH-X",
    })
    item = Item.query.one()
    assert b"SECRET-SCRATCH-X" in client.get(f"/items/{item.id}").data   # officer sees it

    login(client, member)
    for url in ["/items", "/items?q=airpods", f"/items/{item.id}", "/dashboard"]:
        r = client.get(url)
        assert r.status_code == 200
        assert b"SECRET-SCRATCH-X" not in r.data, url


def test_unconfirmed_item_hidden_from_other_members(client, member, other_member):
    login(client, member)
    client.post("/items/new", data={
        "title": "Wallet", "category": "WALLET_CARD", "location_found": "Cafe",
        "date_found": date.today().isoformat(), "private_detail": "x",
    })
    item_id = Item.query.one().id
    assert client.get(f"/items/{item_id}").status_code == 200   # reporter can see it
    login(client, other_member)
    assert client.get(f"/items/{item_id}").status_code == 404
