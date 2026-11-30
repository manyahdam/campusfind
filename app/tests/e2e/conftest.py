"""Fixtures for browser (end-to-end) tests.

Each test gets its own running server on a free port with a fresh database,
with CSRF protection ON, exactly as in production. The tests are skipped when
Playwright or its browser is not installed:

    .venv/bin/python -m pip install -r requirements-dev.txt
    .venv/bin/python -m playwright install chromium
"""
import threading
from datetime import date, timedelta

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

from werkzeug.serving import make_server  # noqa: E402

from campusfind import create_app, db  # noqa: E402
from campusfind.models import Category, Role  # noqa: E402
from campusfind.services.item_service import ItemService  # noqa: E402
from campusfind.services.user_service import UserService  # noqa: E402

PASSWORD = "student123"


@pytest.fixture(scope="session")
def browser():
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except sync_api.Error as e:
            pytest.skip(f"Chromium for Playwright is not installed: {e.message.splitlines()[0]}")
        yield b
        b.close()


@pytest.fixture
def server(tmp_path):
    """Start CampusFind with demo users; yields its base URL."""
    app = create_app({
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'e2e.db'}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "SECRET_KEY": "e2e",
        "MAINTENANCE_INTERVAL_HOURS": 0,
    })
    with app.app_context():
        officer = UserService.register("officer@campus.edu", "Elif Officer", PASSWORD, role=Role.OFFICER)
        UserService.register("ayse@campus.edu", "Ayşe Yılmaz", PASSWORD)
        UserService.register("mehmet@campus.edu", "Mehmet Kaya", PASSWORD)
        ItemService.report_item(officer, title="Blue umbrella", category=Category.OTHER,
                                description="Foldable, white dots.", location_found="Engineering entrance",
                                date_found=date.today() - timedelta(days=1), private_detail="Broken spoke")
    srv = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    srv.app = app
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()
    with app.app_context():
        db.engine.dispose()


@pytest.fixture
def new_user_page(browser, server):
    """Factory: a fresh browser window (own cookies) logged in as the given user."""
    contexts = []

    def make(email):
        ctx = browser.new_context(base_url=server)
        contexts.append(ctx)
        page = ctx.new_page()
        page.set_default_timeout(5000)
        log_in(page, email)
        return page

    yield make
    for ctx in contexts:
        ctx.close()


def log_in(page, email, password=PASSWORD):
    page.goto("/login")
    page.get_by_label("Campus e-mail").fill(email)
    page.get_by_label("Password").fill(password)
    page.get_by_role("button", name="Log in").click()
