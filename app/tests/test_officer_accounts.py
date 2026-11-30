"""Improvement 8: officers can deactivate and reactivate other officer accounts (FR12)."""
import sqlite3

import pytest

from campusfind import create_app, db
from campusfind.models import Role, User
from campusfind.services import BusinessRuleError
from campusfind.services.user_service import UserService
from tests.conftest import login


@pytest.fixture
def second_officer(app):
    return UserService.register("kemal@campus.edu", "Kemal", "password1", role=Role.OFFICER)


def test_deactivated_officer_cannot_log_in(app, officer, second_officer):
    UserService.set_officer_active(officer, second_officer, False)
    with pytest.raises(BusinessRuleError, match="deactivated"):
        UserService.authenticate("kemal@campus.edu", "password1")
    UserService.set_officer_active(officer, second_officer, True)
    assert UserService.authenticate("kemal@campus.edu", "password1") == second_officer


def test_wrong_password_on_deactivated_account_reveals_nothing(app, officer, second_officer):
    UserService.set_officer_active(officer, second_officer, False)
    assert UserService.authenticate("kemal@campus.edu", "wrong-password") is None


@pytest.mark.parametrize("who, target, message", [
    ("officer", "officer", "your own account"),          # cannot lock yourself out
    ("officer", "member", "Only officer accounts"),       # members are not managed here
    ("member", "second_officer", "Only officers"),        # members cannot do it at all
])
def test_deactivation_rules(request, app, officer, second_officer, member, who, target, message):
    acting, victim = request.getfixturevalue(who), request.getfixturevalue(target)
    with pytest.raises(BusinessRuleError, match=message):
        UserService.set_officer_active(acting, victim, False)


def test_session_ends_when_account_is_deactivated(app, client, officer, second_officer):
    login(client, second_officer)
    assert client.get("/officer/").status_code == 200
    UserService.set_officer_active(officer, second_officer, False)
    resp = client.get("/officer/")
    assert resp.status_code == 302 and "/login" in resp.location


def test_login_page_explains_deactivation(app, client, officer, second_officer):
    UserService.set_officer_active(officer, second_officer, False)
    resp = client.post("/login", data={"email": "kemal@campus.edu", "password": "password1"})
    assert resp.status_code == 403 and "deactivated" in resp.get_data(as_text=True)


def test_officer_page_buttons(app, client, officer, second_officer):
    login(client, officer)
    resp = client.post(f"/officer/users/{second_officer.id}/active", data={"active": "0"}, follow_redirects=True)
    assert "is now deactivated" in resp.get_data(as_text=True)
    assert db.session.get(User, second_officer.id).active is False
    html = client.get("/officer/users").get_data(as_text=True)
    assert "Reactivate" in html and "Deactivated" in html


def test_member_cannot_use_deactivate_url(app, client, member, second_officer):
    login(client, member)
    assert client.post(f"/officer/users/{second_officer.id}/active", data={"active": "0"}).status_code == 403


def test_old_database_gets_new_column(tmp_path):
    """A database created before this change (no users.active) still works."""
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, email VARCHAR(120) NOT NULL UNIQUE,"
                " name VARCHAR(80) NOT NULL, password_hash VARCHAR(255) NOT NULL,"
                " role VARCHAR(7) NOT NULL)")
    con.execute("INSERT INTO users VALUES (1, 'old@campus.edu', 'Old', 'x', 'OFFICER')")
    con.commit()
    con.close()
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{path}",
                      "UPLOAD_FOLDER": str(tmp_path / "up"), "MAINTENANCE_INTERVAL_HOURS": 0})
    with app.app_context():
        assert db.session.get(User, 1).active is True
