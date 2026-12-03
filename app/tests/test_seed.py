"""The demo data (flask seed --reset) must build cleanly through the real services."""
from campusfind.models import Claim, ClaimStatus, Item, ItemStatus, User


def test_seed_reset_creates_every_state(app):
    runner = app.test_cli_runner()
    result = runner.invoke(args=["seed", "--reset"])
    assert result.exit_code == 0, result.output
    assert "Seeded 18 items and 7 claims" in result.output

    item_states = {i.status for i in Item.query.all()}
    assert item_states == set(ItemStatus)
    claim_states = {c.status for c in Claim.query.all()}
    assert {ClaimStatus.PENDING, ClaimStatus.APPROVED, ClaimStatus.REJECTED} <= claim_states

    # The two live-demo members start clean, and there is no wallet to confuse the demo search.
    for email in ("ayse@campus.edu", "mehmet@campus.edu"):
        assert Claim.query.filter_by(claimant=User.query.filter_by(email=email).one()).count() == 0
    assert not Item.query.filter(Item.title.ilike("%wallet%")).count()


def test_seed_without_reset_keeps_existing_data(app):
    runner = app.test_cli_runner()
    runner.invoke(args=["seed", "--reset"])
    result = runner.invoke(args=["seed"])
    assert "skipping seed" in result.output
    assert User.query.count() == 8
