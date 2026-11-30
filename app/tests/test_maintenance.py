"""Improvement 6: the daily job runs by itself (no external scheduler needed)."""
from datetime import date, timedelta

from campusfind import db
from campusfind.models import Category, ItemStatus, JobRun, utcnow
from campusfind.services.item_service import ItemService
from campusfind.services.maintenance import MaintenanceService
from tests.conftest import login


def _old_available_item(officer, days):
    item = ItemService.report_item(officer, title="Scarf", category=Category.CLOTHING, description="",
                                   location_found="Gym", date_found=date.today(), private_detail="Red")
    item.available_since = utcnow() - timedelta(days=days)
    db.session.commit()
    return item


def test_run_records_last_run(app, officer):
    _old_available_item(officer, 31)
    assert MaintenanceService.run() == (0, 1)
    job = MaintenanceService.last_run()
    assert job.last_run_at is not None and "1 item(s) expired" in job.last_result


def test_run_if_due_respects_interval(app, officer):
    app.config["MAINTENANCE_INTERVAL_HOURS"] = 24
    now = utcnow()
    assert MaintenanceService.run_if_due(now=now) is True              # never ran -> runs
    assert MaintenanceService.run_if_due(now=now + timedelta(hours=23)) is False
    assert MaintenanceService.run_if_due(now=now + timedelta(hours=24)) is True


def test_interval_zero_turns_auto_run_off(app):
    app.config["MAINTENANCE_INTERVAL_HOURS"] = 0
    assert MaintenanceService.run_if_due() is False
    assert db.session.get(JobRun, "maintenance") is None


def test_first_request_of_the_day_expires_old_items(app, client, officer):
    """Boundary: 31 days old expires, 29 days old does not — with no cron at all."""
    old, fresh = _old_available_item(officer, 31), _old_available_item(officer, 29)
    app.config["MAINTENANCE_INTERVAL_HOURS"] = 24
    login(client, officer)
    client.get("/items")
    assert old.status == ItemStatus.EXPIRED
    assert fresh.status == ItemStatus.AVAILABLE


def test_officer_desk_shows_admin_section(app, client, officer):
    """Regression: the Administration card was inside the <title> block and never shown."""
    login(client, officer)
    html = client.get("/officer/").get_data(as_text=True)
    title = html[html.index("<title>"):html.index("</title>")]
    assert "Administration" not in title
    assert "Run daily maintenance now" in html and "Last run:" in html
