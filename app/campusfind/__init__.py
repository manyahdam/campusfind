"""CampusFind — a campus lost-and-found portal.

Layered architecture (report, Section 5):
  presentation  -> blueprints in auth.py, items.py, officer.py + templates/
  business      -> services/ (ItemService, ClaimService)
  data access   -> models.py (SQLAlchemy)
"""
import os
import secrets

from flask import Flask, abort, request, session
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY="dev-only-change-me",
        SQLALCHEMY_DATABASE_URI="sqlite:///" + os.path.join(app.instance_path, "campusfind.db"),
        UPLOAD_FOLDER=os.path.join(app.instance_path, "uploads"),
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,  # 5 MB photo limit
        # Business-rule parameters (report Section 2.6)
        RETENTION_DAYS=30,       # BR5
        PICKUP_DAYS=7,           # BR6
        MAX_PENDING_CLAIMS=3,    # BR4
        CAMPUS_EMAIL_DOMAIN=None,
        SEARCH_PAGE_SIZE=12,     # items per search page  # e.g. "university.edu.tr"; None = any address
        CSRF_ENABLED=True,
        # The daily job runs on the first request after this many hours.
        # 0 turns it off (then use `flask maintenance` from cron/launchd).
        MAINTENANCE_INTERVAL_HOURS=24,
    )
    # Values like FLASK_SECRET_KEY in the environment override the defaults.
    app.config.from_prefixed_env()
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)

    from . import auth, items, claims, officer, cli
    app.register_blueprint(auth.bp)
    app.register_blueprint(items.bp)
    app.register_blueprint(claims.bp)
    app.register_blueprint(officer.bp)
    cli.register(app)

    _setup_csrf(app)
    _setup_errors(app)
    _setup_maintenance(app)
    from datetime import timedelta
    app.jinja_env.globals["timedelta"] = timedelta

    with app.app_context():
        from . import models  # noqa: F401  (registers tables)
        db.create_all()
        _upgrade_schema()

    return app


# Columns added after the first release: (table, column, SQL type and default).
# create_all() makes new tables but never changes existing ones, so an older
# database (e.g. the seeded demo one) gets the missing columns here.
_ADDED_COLUMNS = [
    ("users", "active", "BOOLEAN NOT NULL DEFAULT 1"),
    ("users", "must_change_password", "BOOLEAN NOT NULL DEFAULT 0"),
]


def _upgrade_schema():
    from sqlalchemy import inspect, text
    inspector = inspect(db.engine)
    for table, column, ddl in _ADDED_COLUMNS:
        existing = {c["name"] for c in inspector.get_columns(table)}
        if column not in existing:
            db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
    db.session.commit()


def _setup_maintenance(app):
    """Run the daily job lazily, so the time-based rules hold even when nobody
    schedules `flask maintenance` (report Section 8, technical debt)."""
    from .services.maintenance import MaintenanceService

    @app.before_request
    def maintenance_if_due():
        if request.endpoint != "static":
            MaintenanceService.run_if_due()


def _setup_errors(app):
    from flask import render_template
    pages = {
        400: ("Bad request", None),
        403: ("Forbidden", "This page is only for Lost-and-Found officers."),
        404: ("Not found", "This page or item does not exist, or is not visible to you."),
        413: ("File too large", "Photos can be at most 5 MB."),
    }
    for code, (title, default_msg) in pages.items():
        def handler(e, code=code, title=title, default_msg=default_msg):
            msg = default_msg or getattr(e, "description", "")
            return render_template("error.html", code=code, title=title, message=msg), code
        app.register_error_handler(code, handler)


def _setup_csrf(app):
    """Minimal CSRF protection: every POST form must echo a per-session token."""

    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf():
        if request.method == "POST" and app.config["CSRF_ENABLED"]:
            sent = request.form.get("_csrf", "")
            if not sent or sent != session.get("_csrf"):
                abort(400, "Invalid or missing form token. Please reload the page and try again.")
