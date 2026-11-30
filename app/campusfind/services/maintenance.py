"""The daily job for the time-based rules (the «timer» actor in the use case diagram).

It can be started three ways, and all of them call MaintenanceService.run():
  1. automatically: the first request after the interval has passed (run_if_due)
  2. by the operating system's scheduler:  flask --app campusfind maintenance
  3. by an officer, with the button on the Officer desk
Running it twice is harmless: both rules only touch items that are overdue.
"""
from datetime import timedelta

from flask import current_app

from .. import db
from ..models import JobRun, utcnow
from .claim_service import ClaimService
from .item_service import ItemService

JOB_NAME = "maintenance"


class MaintenanceService:
    @staticmethod
    def run(now=None):
        """Lapse uncollected approvals (BR6), then expire unclaimed items (BR5).

        The order matters: an item whose approval lapses becomes Available again
        with a fresh 30-day clock, so it must not be expired in the same run.
        Returns (lapsed, expired).
        """
        now = now or utcnow()
        lapsed = ClaimService.lapse_uncollected(now=now)
        expired = ItemService.expire_old_items(now=now)
        job = db.session.get(JobRun, JOB_NAME) or JobRun(name=JOB_NAME)
        job.last_run_at = now
        job.last_result = f"{lapsed} approval(s) lapsed, {expired} item(s) expired"
        db.session.add(job)
        db.session.commit()
        return lapsed, expired

    @staticmethod
    def last_run():
        return db.session.get(JobRun, JOB_NAME)

    @staticmethod
    def run_if_due(now=None):
        """Run the job if it has not run within MAINTENANCE_INTERVAL_HOURS.

        Returns True if it ran. An interval of 0 or None turns this off
        (then only the command or the officer button runs it).
        """
        hours = current_app.config.get("MAINTENANCE_INTERVAL_HOURS")
        if not hours:
            return False
        now = now or utcnow()
        job = MaintenanceService.last_run()
        if job and job.last_run_at and now - job.last_run_at < timedelta(hours=hours):
            return False
        MaintenanceService.run(now=now)
        return True
