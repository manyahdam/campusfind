import pytest

from campusfind import create_app, db
from campusfind.models import Role
from campusfind.services.user_service import UserService


@pytest.fixture
def app(tmp_path):
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "CSRF_ENABLED": False,
        "SECRET_KEY": "test",
        "MAINTENANCE_INTERVAL_HOURS": 0,  # tests run the job explicitly
    })
    with app.app_context():
        yield app
        db.session.remove()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def member(app):
    return UserService.register("ayse@campus.edu", "Ayşe", "password1")


@pytest.fixture
def other_member(app):
    return UserService.register("mehmet@campus.edu", "Mehmet", "password1")


@pytest.fixture
def officer(app):
    return UserService.register("officer@campus.edu", "Elif", "password1", role=Role.OFFICER)


def login(client, user):
    with client.session_transaction() as s:
        s["user_id"] = user.id
