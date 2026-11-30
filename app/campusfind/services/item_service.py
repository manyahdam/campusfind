from datetime import date, timedelta

from flask import current_app
from sqlalchemy import or_

from .. import db
from ..models import Category, Item, ItemEvent, ItemStatus, utcnow
from . import BusinessRuleError

# Items that members may see in search results.
PUBLIC_STATUSES = (ItemStatus.AVAILABLE, ItemStatus.CLAIM_PENDING)


class ItemService:
    @staticmethod
    def report_item(reporter, *, title, category, description, location_found,
                    date_found, private_detail, photo_path=None, today=None):
        """FR2/FR3: register a found item. Returns the new Item."""
        today = today or date.today()
        title, location_found = (title or "").strip(), (location_found or "").strip()
        private_detail = (private_detail or "").strip()

        if not title:
            raise BusinessRuleError("Please give the item a title.")
        if len(title) > 100:
            raise BusinessRuleError("The title can be at most 100 characters.")
        if not location_found:
            raise BusinessRuleError("Please say where the item was found.")
        if not private_detail:
            raise BusinessRuleError("Please add a private identifying detail (only officers will see it).")
        if not isinstance(category, Category):
            raise BusinessRuleError("Please choose a valid category.")
        if date_found is None:
            raise BusinessRuleError("Please give the date the item was found.")
        if date_found > today:  # BR8
            raise BusinessRuleError("The date found cannot be in the future.")

        item = Item(title=title, category=category, description=(description or "").strip(),
                    location_found=location_found, date_found=date_found,
                    private_detail=private_detail, photo_path=photo_path, reporter=reporter,
                    status=ItemStatus.REPORTED)
        item.events.append(ItemEvent(from_status=None, to_status=ItemStatus.REPORTED,
                                     actor=reporter, note="Reported"))
        db.session.add(item)

        # An officer reporting an item is already standing at the office,
        # so the item can be confirmed immediately.
        if reporter.is_officer:
            ItemService._make_available(item, reporter, "Reported at the office")

        db.session.commit()
        return item

    @staticmethod
    def confirm_receipt(officer, item):
        """FR4: the officer confirms the item is physically in the office."""
        if not officer.is_officer:
            raise BusinessRuleError("Only officers can confirm items.")
        if item.status != ItemStatus.REPORTED:
            raise BusinessRuleError("This item has already been confirmed.")
        ItemService._make_available(item, officer, "Received at the office")
        db.session.commit()

    @staticmethod
    def _make_available(item, actor, note):
        item.change_status(ItemStatus.AVAILABLE, by=actor, note=note)
        item.available_since = utcnow()

    @staticmethod
    def _search_query(q="", category=None, location="", date_from=None, date_to=None):
        """FR5: items that are open for claims, matching the filters, newest first."""
        query = Item.query.filter(Item.status.in_(PUBLIC_STATUSES))
        if q:
            like = f"%{q.strip()}%"
            query = query.filter(or_(Item.title.ilike(like), Item.description.ilike(like)))
        if category:
            query = query.filter(Item.category == category)
        if location:
            query = query.filter(Item.location_found.ilike(f"%{location.strip()}%"))
        if date_from:
            query = query.filter(Item.date_found >= date_from)
        if date_to:
            query = query.filter(Item.date_found <= date_to)
        return query.order_by(Item.date_found.desc(), Item.id.desc())

    @staticmethod
    def search(q="", category=None, location="", date_from=None, date_to=None):
        """All matching items as a list, without paging."""
        return ItemService._search_query(q, category, location, date_from, date_to).all()

    @staticmethod
    def search_page(page=1, per_page=None, **filters):
        """One page of matching items for the search screen.

        Returns a Flask-SQLAlchemy Pagination (items, page, pages, total).
        A page number past the end is clamped to the last page.
        """
        per_page = per_page or current_app.config["SEARCH_PAGE_SIZE"]
        query = ItemService._search_query(**filters)
        last = max(1, -(-query.count() // per_page))  # ceiling division
        page = min(max(1, page or 1), last)
        return query.paginate(page=page, per_page=per_page, error_out=False)

    @staticmethod
    def expire_old_items(now=None):
        """FR10/BR5: Available items older than the retention period become Expired.

        Items with a pending claim are CLAIM_PENDING, not AVAILABLE, so they are
        skipped until an officer decides the claim (exception flow E2).
        Returns the number of expired items.
        """
        now = now or utcnow()
        cutoff = now - timedelta(days=current_app.config["RETENTION_DAYS"])
        old = Item.query.filter(Item.status == ItemStatus.AVAILABLE,
                                Item.available_since < cutoff).all()
        for item in old:
            item.change_status(ItemStatus.EXPIRED, by=None,
                               note=f"Unclaimed for {current_app.config['RETENTION_DAYS']} days")
        db.session.commit()
        return len(old)
