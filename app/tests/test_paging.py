"""Improvement 7: search results are split into pages."""
from datetime import date, timedelta

from campusfind import db
from campusfind.models import Category, Item, ItemStatus
from campusfind.services.item_service import ItemService
from tests.conftest import login


def _items(officer, n):
    """n Available items, item 0 found today, item 1 yesterday, ..."""
    for i in range(n):
        db.session.add(Item(title=f"Item {i:02d}", category=Category.OTHER, description="",
                            location_found="Hall", date_found=date.today() - timedelta(days=i),
                            private_detail="x", reporter=officer, status=ItemStatus.AVAILABLE))
    db.session.commit()


def test_pages_split_and_order(app, officer):
    _items(officer, 25)
    p1 = ItemService.search_page(page=1, per_page=12)
    p3 = ItemService.search_page(page=3, per_page=12)
    assert (p1.total, p1.pages) == (25, 3)
    assert [i.title for i in p1.items][:2] == ["Item 00", "Item 01"]   # newest first
    assert [i.title for i in p3.items] == ["Item 24"]                    # 25 = 12 + 12 + 1


def test_page_boundaries(app, officer):
    _items(officer, 12)
    assert ItemService.search_page(page=1, per_page=12).pages == 1      # exactly one full page
    assert ItemService.search_page(page=99, per_page=12).page == 1      # past the end -> last page
    assert ItemService.search_page(page=-5, per_page=12).page == 1      # nonsense -> first page
    empty = ItemService.search_page(page=3, per_page=12, q="nothing")
    assert (empty.page, empty.items) == (1, [])                         # no results -> page 1, empty


def test_search_page_keeps_filters_in_links(app, client, officer, member):
    _items(officer, 30)
    app.config["SEARCH_PAGE_SIZE"] = 10
    login(client, member)
    html = client.get("/items?q=Item&page=2").get_data(as_text=True)
    assert "page 2 of 3" in html
    assert "Item 10" in html and "Item 09" not in html
    assert "q=Item&amp;page=3" in html and "q=Item&amp;page=1" in html


def test_bad_page_parameter_is_ignored(app, client, member):
    login(client, member)
    assert client.get("/items?page=abc").status_code == 200
