"""Command-line tools:  flask --app campusfind <command>

  seed         create demo accounts and items (for the presentation)
  maintenance  apply the time-based rules; run once a day (the «timer» actor)
"""
from datetime import date, timedelta

import click

from . import db
from .models import Category, Role, User
from .services.claim_service import ClaimService
from .services.item_service import ItemService
from .services.user_service import UserService


def register(app):
    @app.cli.command("maintenance")
    def maintenance():
        """Lapse uncollected approvals (BR6), then expire unclaimed items (BR5)."""
        lapsed = ClaimService.lapse_uncollected()
        expired = ItemService.expire_old_items()
        click.echo(f"Lapsed {lapsed} approval(s). Expired {expired} item(s).")

    @app.cli.command("seed")
    def seed():
        """Create demo users and items. Safe to run once on an empty database."""
        if User.query.first():
            click.echo("Database already has users; skipping seed.")
            return
        officer = UserService.register("officer@campus.edu", "Elif Officer", "officer123", role=Role.OFFICER)
        ayse = UserService.register("ayse@campus.edu", "Ayşe Yılmaz", "student123")
        mehmet = UserService.register("mehmet@campus.edu", "Mehmet Kaya", "student123")

        today = date.today()
        demo = [
            (mehmet, "Black leather wallet", Category.WALLET_CARD, "Found under a table.", "Cafeteria", 2, "Contains a library card with initials A.Y."),
            (officer, "AirPods Pro case", Category.ELECTRONICS, "White case, no earbuds missing.", "Library, 2nd floor", 1, "Small scratch shaped like an X on the lid"),
            (officer, "Blue umbrella", Category.OTHER, "Foldable, blue with white dots.", "Engineering building entrance", 5, "Broken spoke on one side"),
            (officer, "Car keys (Fiat)", Category.KEYS, "Fiat key with a red keyring.", "Parking lot B", 3, "Keyring says 'Izmir 2019'"),
            (ayse, "Calculus textbook", Category.BOOK, "Thomas' Calculus, 14th edition.", "Lecture hall A-101", 0, "Name written inside cover: M. Kaya"),
        ]
        for reporter, title, cat, desc, loc, days_ago, secret in demo:
            ItemService.report_item(reporter, title=title, category=cat, description=desc,
                                    location_found=loc, date_found=today - timedelta(days=days_ago),
                                    private_detail=secret)
        db.session.commit()
        click.echo("Seeded: officer@campus.edu / officer123, ayse@campus.edu and mehmet@campus.edu / student123")
