"""NFR1: a search over 5,000 stored items returns in under 1 second."""
import time
from datetime import date, timedelta

from campusfind import db
from campusfind.models import Category, Item, ItemStatus, utcnow
from campusfind.services.item_service import ItemService


def test_search_5000_items_under_one_second(officer):
    cats = list(Category)
    db.session.bulk_save_objects([
        Item(title=f"Item {i} {'wallet' if i % 10 == 0 else 'thing'}", category=cats[i % len(cats)],
             description="", location_found=f"Building {i % 20}", date_found=date.today() - timedelta(days=i % 60),
             private_detail="x", status=ItemStatus.AVAILABLE, available_since=utcnow(), reporter_id=officer.id)
        for i in range(5000)
    ])
    db.session.commit()

    start = time.perf_counter()
    results = ItemService.search(q="wallet", category=Category.ELECTRONICS, location="Building 1",
                                 date_from=date.today() - timedelta(days=30))
    unfiltered = ItemService.search()
    elapsed = time.perf_counter() - start

    assert len(unfiltered) == 5000
    assert elapsed < 1.0, f"search took {elapsed:.3f}s"
