"""Improvement 9: change your password; officers reset forgotten passwords at the desk."""
import pytest

from campusfind.services import BusinessRuleError
from campusfind.services.user_service import TEMP_LENGTH, UserService
from tests.conftest import login


def test_change_password(app, member):
    UserService.change_password(member, "password1", "newpassword", "newpassword")
    assert UserService.authenticate("ayse@campus.edu", "newpassword") == member
    assert UserService.authenticate("ayse@campus.edu", "password1") is None


@pytest.mark.parametrize("current, new, confirm, message", [
    ("wrong-one", "newpassword", "newpassword", "current password"),
    ("password1", "short7c", "short7c", "at least 8"),               # boundary: 7 characters
    ("password1", "newpassword", "newpassw0rd", "do not match"),
    ("password1", "password1", "password1", "different"),
])
def test_change_password_rules(app, member, current, new, confirm, message):
    with pytest.raises(BusinessRuleError, match=message):
        UserService.change_password(member, current, new, confirm)


def test_eight_characters_is_enough(app, member):
    UserService.change_password(member, "password1", "eightch8", "eightch8")  # boundary: exactly 8


def test_office_reset_gives_one_time_password(app, officer, member):
    user, temp = UserService.reset_password(officer, "AYSE@campus.edu ")
    assert user == member and len(temp) == TEMP_LENGTH
    assert member.must_change_password is True
    assert UserService.authenticate("ayse@campus.edu", temp) == member
    assert UserService.authenticate("ayse@campus.edu", "password1") is None   # old one no longer works


@pytest.mark.parametrize("who, email, message", [
    ("member", "mehmet@campus.edu", "Only officers"),
    ("officer", "nobody@campus.edu", "no account"),
    ("officer", "officer@campus.edu", "your own account"),
])
def test_reset_rules(request, app, officer, member, other_member, who, email, message):
    with pytest.raises(BusinessRuleError, match=message):
        UserService.reset_password(request.getfixturevalue(who), email)


def test_temporary_password_only_opens_change_page(app, client, officer, member):
    _, temp = UserService.reset_password(officer, "ayse@campus.edu")
    login(client, member)
    resp = client.get("/items")
    assert resp.status_code == 302 and resp.location.endswith("/account/password")
    resp = client.post("/account/password", data={"current": temp, "new": "brandnew1", "confirm": "brandnew1"})
    assert resp.status_code == 302 and member.must_change_password is False
    assert client.get("/items").status_code == 200


def test_reset_page_shows_password_once_and_not_in_cookie(app, client, officer, member):
    login(client, officer)
    resp = client.post("/officer/password-reset", data={"email": "ayse@campus.edu"})
    html = resp.get_data(as_text=True)
    assert resp.status_code == 200 and "Temporary password for" in html
    with client.session_transaction() as s:
        assert "_flashes" not in s                      # nothing about the password in the cookie
    assert "Temporary password for" not in client.get("/officer/users").get_data(as_text=True)


def test_member_cannot_reset_passwords(app, client, member, other_member):
    login(client, member)
    assert client.post("/officer/password-reset", data={"email": "mehmet@campus.edu"}).status_code == 403


def test_login_page_explains_forgotten_password(client):
    assert "campus ID to the Lost-and-Found office" in client.get("/login").get_data(as_text=True)
