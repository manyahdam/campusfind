"""Domain model — matches the class diagram (report Figure 4.3).

Item status changes go through Item.change_status(), which enforces the
transition table below (State pattern, report Section 5.3) and records an
ItemEvent for every change (FR11).
"""
import enum
from datetime import datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from . import db


def utcnow():
    # SQLite stores naive datetimes; we always store UTC.
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Role(enum.Enum):
    MEMBER = "Member"
    OFFICER = "Officer"


class Category(enum.Enum):
    ELECTRONICS = "Electronics"
    WALLET_CARD = "Wallet / card"
    KEYS = "Keys"
    CLOTHING = "Clothing"
    BAG = "Bag"
    BOOK = "Book"
    OTHER = "Other"


class ItemStatus(enum.Enum):
    REPORTED = "Reported"
    AVAILABLE = "Available"
    CLAIM_PENDING = "Claim pending"
    AWAITING_PICKUP = "Awaiting pickup"
    COLLECTED = "Collected"
    EXPIRED = "Expired"


class ClaimStatus(enum.Enum):
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    LAPSED = "Lapsed"


# The only legal status changes (report Section 5.3, transition table).
ALLOWED_TRANSITIONS = {
    ItemStatus.REPORTED: {ItemStatus.AVAILABLE},
    ItemStatus.AVAILABLE: {ItemStatus.CLAIM_PENDING, ItemStatus.EXPIRED},
    ItemStatus.CLAIM_PENDING: {ItemStatus.AWAITING_PICKUP, ItemStatus.AVAILABLE},
    ItemStatus.AWAITING_PICKUP: {ItemStatus.COLLECTED, ItemStatus.AVAILABLE},
    ItemStatus.COLLECTED: set(),
    ItemStatus.EXPIRED: set(),
}


class InvalidTransition(Exception):
    """Raised when code tries an item status change that the table forbids."""


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(Role), nullable=False, default=Role.MEMBER)
    active = db.Column(db.Boolean, nullable=False, default=True)  # False = cannot log in
    must_change_password = db.Column(db.Boolean, nullable=False, default=False)  # after an office reset

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)  # salted hash (NFR2)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_officer(self):
        return self.role == Role.OFFICER

    def __repr__(self):
        return f"<User {self.email} {self.role.name}>"


class Item(db.Model):
    __tablename__ = "items"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    category = db.Column(db.Enum(Category), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    location_found = db.Column(db.String(120), nullable=False)
    date_found = db.Column(db.Date, nullable=False, index=True)
    private_detail = db.Column(db.String(255), nullable=False)  # Officers only (NFR3)
    photo_path = db.Column(db.String(255))
    status = db.Column(db.Enum(ItemStatus), nullable=False, default=ItemStatus.REPORTED, index=True)
    reported_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    available_since = db.Column(db.DateTime)  # set when the office confirms receipt (BR5 clock)

    reporter_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    reporter = db.relationship("User", backref="reported_items")

    claims = db.relationship("Claim", back_populates="item", cascade="all, delete-orphan",
                             order_by="Claim.created_at")
    events = db.relationship("ItemEvent", back_populates="item", cascade="all, delete-orphan",
                             order_by="ItemEvent.timestamp")

    def is_claimable(self):
        return self.status in (ItemStatus.AVAILABLE, ItemStatus.CLAIM_PENDING)

    def change_status(self, to, by=None, note=""):
        """Move to a new status if the transition table allows it, and log it.

        `by` is the acting User, or None when the maintenance job acts.
        """
        if to not in ALLOWED_TRANSITIONS[self.status]:
            raise InvalidTransition(f"{self.status.name} -> {to.name} is not allowed")
        self.events.append(ItemEvent(from_status=self.status, to_status=to, actor=by, note=note))
        self.status = to

    def __repr__(self):
        return f"<Item {self.id} {self.title!r} {self.status.name}>"


class Claim(db.Model):
    __tablename__ = "claims"

    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.Enum(ClaimStatus), nullable=False, default=ClaimStatus.PENDING, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    decided_at = db.Column(db.DateTime)
    reason = db.Column(db.String(255))
    collected_at = db.Column(db.DateTime)

    item_id = db.Column(db.Integer, db.ForeignKey("items.id"), nullable=False)
    item = db.relationship("Item", back_populates="claims")
    claimant_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    claimant = db.relationship("User", foreign_keys=[claimant_id], backref="claims")
    decided_by_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    decided_by = db.relationship("User", foreign_keys=[decided_by_id])

    def is_open(self):
        return self.status == ClaimStatus.PENDING


class ItemEvent(db.Model):
    """One row of an item's status history (FR11)."""
    __tablename__ = "item_events"

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, nullable=False, default=utcnow)
    from_status = db.Column(db.Enum(ItemStatus))  # None for the first event
    to_status = db.Column(db.Enum(ItemStatus), nullable=False)
    note = db.Column(db.String(255), default="")

    item_id = db.Column(db.Integer, db.ForeignKey("items.id"), nullable=False)
    item = db.relationship("Item", back_populates="events")
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"))  # None = system job
    actor = db.relationship("User")


class JobRun(db.Model):
    """When a background job last ran (used by the automatic daily maintenance)."""
    __tablename__ = "job_runs"

    name = db.Column(db.String(40), primary_key=True)
    last_run_at = db.Column(db.DateTime)
    last_result = db.Column(db.String(255))
