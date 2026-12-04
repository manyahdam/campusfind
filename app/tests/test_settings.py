"""Settings page: account details, password change, night mode and log out in one place."""
from campusfind.services.user_service import UserService

from tests.conftest import login


def test_settings_needs_login(client):
    resp = client.get("/account")
    assert resp.status_code == 302 and "/login" in resp.location


def test_settings_shows_account_and_all_sections(client, member):
    login(client, member)
    html = client.get("/account").get_data(as_text=True)
    assert "ayse@campus.edu" in html and "Member" in html
    for section in ("Appearance", "Dark (night mode)", "Change password", "Log out"):
        assert section in html
    assert 'action="/logout"' in html


def test_nav_links_to_settings_instead_of_logout(client, member):
    login(client, member)
    html = client.get("/items").get_data(as_text=True)
    assert 'href="/account"' in html
    assert 'action="/logout"' not in html


def test_change_password_from_settings_returns_to_settings(app, client, member):
    login(client, member)
    resp = client.post("/account/password", data={"from": "settings", "current": "password1",
                                                  "new": "brandnew1", "confirm": "brandnew1"})
    assert resp.status_code == 302 and resp.location.endswith("/account")
    assert UserService.authenticate("ayse@campus.edu", "brandnew1")


def test_wrong_current_password_stays_on_settings(client, member):
    login(client, member)
    resp = client.post("/account/password", data={"from": "settings", "current": "wrong-one",
                                                  "new": "brandnew1", "confirm": "brandnew1"})
    html = resp.get_data(as_text=True)
    assert resp.status_code == 400 and "<h1>Settings</h1>" in html and "current password" in html


def test_temporary_password_page_offers_log_out(app, client, officer, member):
    UserService.reset_password(officer, "ayse@campus.edu")
    login(client, member)
    assert "Log out instead" in client.get("/account/password").get_data(as_text=True)
    assert client.get("/account").status_code == 302  # settings stay locked until the password is changed
