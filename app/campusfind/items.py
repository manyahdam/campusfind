"""Presentation layer: search, report and view items; member dashboard."""
import os
import uuid
from datetime import date

from flask import (Blueprint, abort, current_app, flash, g, redirect, render_template,
                   request, send_from_directory, url_for)
from werkzeug.utils import secure_filename

from . import db
from .auth import login_required
from .models import Category, Claim, Item, ItemStatus
from .services import BusinessRuleError
from .services.item_service import PUBLIC_STATUSES, ItemService

bp = Blueprint("items", __name__)

PHOTO_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}


def _parse_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def _parse_category(value):
    try:
        return Category[value] if value else None
    except KeyError:
        return None


@bp.route("/")
def index():
    return redirect(url_for("items.search"))


@bp.route("/items")
@login_required
def search():
    args = request.args
    page = ItemService.search_page(
        page=args.get("page", 1, type=int),
        q=args.get("q", ""), category=_parse_category(args.get("category")),
        location=args.get("location", ""),
        date_from=_parse_date(args.get("date_from")), date_to=_parse_date(args.get("date_to")),
    )

    def page_url(n):
        """Same filters, another page."""
        return url_for("items.search", **{**args.to_dict(), "page": n})

    return render_template("items/search.html", page=page, items=page.items, args=args,
                           categories=Category, page_url=page_url)


@bp.route("/items/new", methods=["GET", "POST"])
@login_required
def report():
    if request.method == "POST":
        f = request.form
        try:
            photo_path = _save_photo(request.files.get("photo"))
            item = ItemService.report_item(
                g.user, title=f.get("title"), category=_parse_category(f.get("category")),
                description=f.get("description"), location_found=f.get("location_found"),
                date_found=_parse_date(f.get("date_found")), private_detail=f.get("private_detail"),
                photo_path=photo_path,
            )
        except BusinessRuleError as e:
            flash(str(e), "error")
            return render_template("items/report.html", form=f, categories=Category,
                                   today=date.today().isoformat()), 400
        if item.status == ItemStatus.REPORTED:
            flash("Thank you! Please hand the item in at the Lost-and-Found office. "
                  "It becomes searchable once an officer confirms it.", "success")
        else:
            flash("Item registered and now visible in search.", "success")
        return redirect(url_for("items.detail", item_id=item.id))
    return render_template("items/report.html", form={}, categories=Category,
                           today=date.today().isoformat())


def _save_photo(file):
    if not file or not file.filename:
        return None
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in PHOTO_EXTENSIONS:
        raise BusinessRuleError("The photo must be a PNG, JPG, GIF or WEBP image.")
    name = f"{uuid.uuid4().hex}.{ext}"
    file.save(os.path.join(current_app.config["UPLOAD_FOLDER"], secure_filename(name)))
    return name


@bp.route("/uploads/<path:name>")
@login_required
def photo(name):
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], name)


@bp.route("/items/<int:item_id>")
@login_required
def detail(item_id):
    item = db.get_or_404(Item, item_id)
    my_claim = Claim.query.filter_by(item_id=item.id, claimant_id=g.user.id).first()
    # Members only see public items, plus items they reported or claimed themselves.
    if not (g.user.is_officer or item.status in PUBLIC_STATUSES
            or item.reporter_id == g.user.id or my_claim is not None):
        abort(404)
    can_claim = item.is_claimable() and my_claim is None and item.reporter_id != g.user.id
    return render_template("items/detail.html", item=item, my_claim=my_claim, can_claim=can_claim)


@bp.route("/dashboard")
@login_required
def dashboard():
    reported = Item.query.filter_by(reporter_id=g.user.id).order_by(Item.reported_at.desc()).all()
    claims = Claim.query.filter_by(claimant_id=g.user.id).order_by(Claim.created_at.desc()).all()
    return render_template("dashboard.html", reported=reported, claims=claims)
