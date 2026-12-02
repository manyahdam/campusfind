"""Demo data for the presentation:  flask --app campusfind seed --reset

Every item goes through the real services, so all business rules and the
item history apply. Afterwards the timestamps are moved back to the day each
step "happened", so the history, the expiry countdown and the pickup deadline
look like a few weeks of real use.

Ayşe and Mehmet are kept free of claims: they are the two members in the live
demo, and the wallet in the demo is reported live, so there is no wallet here.
"""
from datetime import date, datetime, time, timedelta

from . import db
from .models import Category, ItemEvent, Role
from .services.claim_service import ClaimService
from .services.item_service import ItemService
from .services.maintenance import MaintenanceService
from .services.user_service import UserService

C = Category


def _at(days_ago, hour=10, minute=0):
    return datetime.combine(date.today() - timedelta(days=days_ago), time(hour, minute))


def _stamp(item, when):
    """Move the newest history row of an item back to `when` (if it was just created)."""
    last = (ItemEvent.query.filter_by(item_id=item.id)
            .order_by(ItemEvent.id.desc()).first())
    if last.timestamp > when:
        last.timestamp = when


def seed_demo():
    # --- accounts -------------------------------------------------------
    elif_ = UserService.register("officer@campus.edu", "Elif Şahin", "officer123", role=Role.OFFICER)
    burak = UserService.register("burak@campus.edu", "Burak Aydın", "officer123", role=Role.OFFICER)
    ayse = UserService.register("ayse@campus.edu", "Ayşe Yılmaz", "student123")
    mehmet = UserService.register("mehmet@campus.edu", "Mehmet Kaya", "student123")
    zeynep = UserService.register("zeynep@campus.edu", "Zeynep Demir", "student123")
    can = UserService.register("can@campus.edu", "Can Öztürk", "student123")
    selin = UserService.register("selin@campus.edu", "Selin Arslan", "student123")
    emre = UserService.register("emre@campus.edu", "Emre Çelik", "student123")

    items = {}

    def report(key, reporter, days_ago, title, cat, desc, loc, secret, confirm_after=0, by=elif_):
        """Report an item; members' items are confirmed by an officer `confirm_after` days later
        (None = not yet handed in at the office)."""
        item = ItemService.report_item(reporter, title=title, category=cat, description=desc,
                                       location_found=loc, date_found=date.today() - timedelta(days=days_ago),
                                       private_detail=secret)
        reported = _at(days_ago, 11, 15)
        item.reported_at = reported
        if reporter.is_officer:  # report + confirm happen together at the desk
            for ev in item.events:
                ev.timestamp = reported
            item.available_since = reported
        else:
            _stamp(item, reported)
            if confirm_after is not None:
                ItemService.confirm_receipt(by, item)
                when = _at(days_ago - confirm_after, 15, 30)
                _stamp(item, when)
                item.available_since = when
        db.session.commit()
        items[key] = item
        return item

    def claim(item, member, days_ago, text):
        c = ClaimService.submit_claim(member, item, text)
        c.created_at = _at(days_ago, 13, 40)
        if item.status.name == "CLAIM_PENDING" and len(item.claims) == 1:
            _stamp(item, c.created_at)
        db.session.commit()
        return c

    def approve(c, days_ago, by=elif_):
        ClaimService.approve(by, c)
        c.decided_at = _at(days_ago, 9, 20)
        for other in c.item.claims:
            if other.decided_at and other.id != c.id:
                other.decided_at = c.decided_at
        _stamp(c.item, c.decided_at)
        db.session.commit()

    def reject(c, days_ago, reason, by=elif_):
        ClaimService.reject(by, c, reason)
        c.decided_at = _at(days_ago, 9, 45)
        _stamp(c.item, c.decided_at)
        db.session.commit()

    def collect(c, days_ago, by=elif_):
        ClaimService.record_collection(by, c, id_checked=True)
        c.collected_at = _at(days_ago, 12, 5)
        _stamp(c.item, c.collected_at)
        db.session.commit()

    # --- student ID cards: the most common case in our 12 interviews ----
    report("id1", can, 2, "Student ID card", C.WALLET_CARD,
           "Blue university ID card in a clear plastic holder.", "Cafeteria, near the cash desk",
           "Student number ends in 147; holder has a cat sticker", confirm_after=0)
    report("id2", selin, 4, "Student ID card with lanyard", C.WALLET_CARD,
           "University ID card on a red lanyard.", "Dormitory B, ground-floor lounge",
           "Lanyard says 'Galatasaray'; photo shows a person with glasses", confirm_after=1)
    report("id3", burak, 6, "Student ID card", C.WALLET_CARD,
           "Found on a desk after a lecture.", "Classroom C-204",
           "Faculty of Engineering, student number ends in 093")
    report("id4", elif_, 9, "Student ID card and bus card", C.WALLET_CARD,
           "Two cards held together with a rubber band.", "Cafeteria, upstairs tables",
           "Bus card is an İstanbulkart with 'E.Ç.' scratched on it")

    # --- other typical items ---------------------------------------------
    report("airpods", elif_, 3, "AirPods Pro case", C.ELECTRONICS,
           "White charging case, both earbuds inside.", "Library, 2nd floor",
           "Small X-shaped scratch on the lid")
    report("charger", zeynep, 1, "USB-C laptop charger", C.ELECTRONICS,
           "65 W white charger with cable.", "Library, silent study room",
           "Cable is wrapped with green tape near the plug", confirm_after=0)
    report("calc", burak, 5, "Scientific calculator", C.ELECTRONICS,
           "Casio fx-991, grey.", "Exam hall D-1",
           "Initials 'S.A.' written with marker on the back")
    report("keys", elif_, 7, "Car keys (Fiat)", C.KEYS,
           "Fiat key with a red keyring.", "Parking lot B",
           "Keyring says 'Izmir 2019'")
    report("dormkey", can, 3, "Dorm room key", C.KEYS,
           "Single key on a small ring.", "Dormitory A, laundry room",
           "Key tag number 3-12", confirm_after=0)
    report("hoodie", burak, 8, "Grey hoodie", C.CLOTHING,
           "Grey zip hoodie, size M.", "Sports hall changing room",
           "Name label inside the collar: 'C. Ö.'")
    report("backpack", elif_, 10, "Black backpack", C.BAG,
           "Black backpack with a laptop sleeve, no laptop inside.", "Classroom A-101",
           "Contains a notebook with 'Data Structures' on the cover")
    report("umbrella", burak, 12, "Blue umbrella", C.OTHER,
           "Foldable, blue with white dots.", "Engineering building entrance",
           "One spoke is broken")
    report("bottle", selin, 2, "Steel water bottle", C.OTHER,
           "Black steel bottle, 750 ml.", "Cafeteria, near the windows",
           "Dent on the bottom and a 'NASA' sticker", confirm_after=0)
    report("book", zeynep, 6, "Calculus textbook", C.BOOK,
           "Thomas' Calculus, 14th edition.", "Lecture hall A-101",
           "Name written inside the cover: K. Yıldız", confirm_after=1)
    report("glasses", elif_, 14, "Glasses in a brown case", C.OTHER,
           "Black-framed reading glasses.", "Library entrance",
           "Case has an optician's sticker from Kadıköy")

    # Waiting at the office desk to be confirmed (officer dashboard: "to confirm")
    report("earphones", emre, 0, "Wired earphones", C.ELECTRONICS,
           "White wired earphones with a USB-C plug.", "Classroom C-204",
           "Left earbud has a small crack", confirm_after=None)
    report("scarf", zeynep, 1, "Wool scarf", C.CLOTHING,
           "Dark green wool scarf.", "Dormitory B, entrance",
           "Small hole near one end", confirm_after=None)

    # --- claims in every state ------------------------------------------
    # Pending, two competing claims: something for the officer to review live.
    claim(items["airpods"], zeynep, 1,
          "My AirPods Pro, lost in the library on the 2nd floor. The lid has a scratch.")
    claim(items["airpods"], emre, 0,
          "I lost white AirPods somewhere on campus last week.")
    claim(items["calc"], selin, 2,
          "Casio fx-991 that I forgot in the exam hall; my initials S.A. are on the back.")

    # Approved, waiting for pickup (shows the 7-day deadline).
    hoodie = claim(items["hoodie"], can, 6,
                   "My grey zip hoodie, size M, left in the sports hall. My initials are inside.")
    approve(hoodie, 5)

    # Collected: the full story, visible in the item history.
    id4 = claim(items["id4"], emre, 8,
                "My student ID and İstanbulkart, held with a rubber band. I scratched E.Ç. on the bus card.")
    approve(id4, 7)
    collect(id4, 6, by=burak)

    keys = claim(items["keys"], can, 6, "Fiat car key with a red keyring from Izmir.")
    approve(keys, 5, by=burak)
    collect(keys, 5)

    # Rejected with a reason; the item went back to Available.
    umbrella = claim(items["umbrella"], emre, 9, "A blue umbrella I lost in the rain.")
    reject(umbrella, 8, "The description does not match the item's identifying detail.")

    # --- an old item that the daily job has expired (BR5) ---------------
    old = report("old", elif_, 40, "Black jacket", C.CLOTHING,
                 "Black rain jacket, size L.", "Sports hall", "Torn left pocket")
    old.available_since = _at(40, 11, 15)
    db.session.commit()
    MaintenanceService.run()

    return ["officer@campus.edu / officer123 (Elif, officer)",
            "burak@campus.edu / officer123 (Burak, second officer)",
            "ayse@campus.edu, mehmet@campus.edu / student123 (live demo, no claims yet)",
            "zeynep, can, selin, emre @campus.edu / student123 (background users)"]
