"""Command-line tools:  flask --app campusfind <command>

  seed         create demo accounts, items and claims (--reset wipes the database first)
  maintenance  apply the time-based rules now (the app also runs them by itself once a day)
"""
import click

from . import db
from .demo_data import seed_demo
from .models import Claim, Item, User
from .services.maintenance import MaintenanceService


def register(app):
    @app.cli.command("maintenance")
    def maintenance():
        """Lapse uncollected approvals (BR6), then expire unclaimed items (BR5)."""
        lapsed, expired = MaintenanceService.run()
        click.echo(f"Lapsed {lapsed} approval(s). Expired {expired} item(s).")

    @app.cli.command("seed")
    @click.option("--reset", is_flag=True, help="Delete ALL data first and start from a clean database.")
    def seed(reset):
        """Create demo accounts, items and claims (for the presentation)."""
        if reset:
            db.drop_all()
            db.create_all()
        elif User.query.first():
            click.echo("Database already has users; skipping seed. Use --reset to start over.")
            return
        for line in seed_demo():
            click.echo(line)
        click.echo(f"Seeded {Item.query.count()} items and {Claim.query.count()} claims.")
