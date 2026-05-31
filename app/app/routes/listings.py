"""Listing routes and API endpoints for SwapLah."""
from flask import (
    Blueprint, request, session, redirect, url_for,
    render_template, flash, jsonify
)
from app.models import db, Listing, CATEGORIES, CONDITIONS
from app.utils.security import login_required, get_current_user_id
from app.utils.validators import validate_listing

listings_bp = Blueprint("listings", __name__)

PAGE_SIZE = 10


@listings_bp.route("/")
@login_required
def index():
    """Browse all active listings with search/filter and pagination."""
    page = request.args.get("page", 1, type=int)
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()
    condition = request.args.get("condition", "").strip()

    query = Listing.query.filter_by(is_deleted=False)

    if search:
        like = f"%{search}%"
        query = query.filter(
            (Listing.title.ilike(like)) | (Listing.description.ilike(like))
        )
    if category:
        query = query.filter_by(category=category)
    if condition:
        query = query.filter_by(condition=condition)

    query = query.order_by(Listing.listing_date.desc())
    pagination = query.paginate(page=page, per_page=PAGE_SIZE, error_out=False)

    return render_template(
        "listings/index.html",
        listings=pagination.items,
        pagination=pagination,
        categories=CATEGORIES,
        conditions=CONDITIONS,
        search=search,
        selected_category=category,
        selected_condition=condition,
    )


@listings_bp.route("/listings/new", methods=["GET", "POST"])
@login_required
def create_listing():
    """Create a new listing."""
    if request.method == "GET":
        return render_template("listings/create.html",
                               categories=CATEGORIES, conditions=CONDITIONS)

    data = {k: v.strip() for k, v in request.form.items()}
    errors = validate_listing(data)

    if errors:
        return render_template("listings/create.html", errors=errors, data=data,
                               categories=CATEGORIES, conditions=CONDITIONS)

    listing = Listing(
        title=data["title"],
        description=data["description"],
        price=data["price"],
        category=data["category"],
        condition=data["condition"],
        image_url=data.get("image_url", ""),
        seller_id=get_current_user_id(),
    )
    db.session.add(listing)
    db.session.commit()
    flash("Listing created successfully.", "success")
    return redirect(url_for("listings.view_listing", listing_id=listing.id))


@listings_bp.route("/listings/<listing_id>")
@login_required
def view_listing(listing_id):
    """View a single listing detail page."""
    listing = Listing.query.filter_by(id=listing_id, is_deleted=False).first_or_404()
    return render_template("listings/detail.html", listing=listing)


@listings_bp.route("/listings/<listing_id>/edit", methods=["GET", "POST"])
@login_required
def edit_listing(listing_id):
    """Edit a listing - owner only."""
    listing = Listing.query.filter_by(id=listing_id, is_deleted=False).first_or_404()

    if listing.seller_id != get_current_user_id():
        flash("You can only edit your own listings.", "danger")
        return redirect(url_for("listings.view_listing", listing_id=listing_id))

    if request.method == "GET":
        return render_template("listings/edit.html", listing=listing,
                               categories=CATEGORIES, conditions=CONDITIONS)

    data = {k: v.strip() for k, v in request.form.items()}
    errors = validate_listing(data)

    if errors:
        return render_template("listings/edit.html", listing=listing, errors=errors,
                               categories=CATEGORIES, conditions=CONDITIONS)

    listing.title = data["title"]
    listing.description = data["description"]
    listing.price = data["price"]
    listing.category = data["category"]
    listing.condition = data["condition"]
    listing.image_url = data.get("image_url", listing.image_url)
    db.session.commit()
    flash("Listing updated.", "success")
    return redirect(url_for("listings.view_listing", listing_id=listing_id))


@listings_bp.route("/listings/<listing_id>/delete", methods=["POST"])
@login_required
def delete_listing(listing_id):
    """Soft-delete a listing - owner only."""
    listing = Listing.query.filter_by(id=listing_id, is_deleted=False).first_or_404()

    if listing.seller_id != get_current_user_id():
        flash("You can only delete your own listings.", "danger")
        return redirect(url_for("listings.view_listing", listing_id=listing_id))

    listing.is_deleted = True
    db.session.commit()
    flash("Listing deleted.", "success")
    return redirect(url_for("listings.index"))


# ── API ENDPOINTS ──────────────────────────────────────────────────────────

@listings_bp.route("/api/health")
def health_check():
    """Health check endpoint."""
    return jsonify({"status": "ok"}), 200


@listings_bp.route("/api/listings", methods=["GET"])
def api_get_listings():
    """Return all active listings as JSON with optional filters."""
    category = request.args.get("category", "").strip()
    search = request.args.get("search", "").strip()

    query = Listing.query.filter_by(is_deleted=False)

    if category:
        query = query.filter_by(category=category)
    if search:
        like = f"%{search}%"
        query = query.filter(
            (Listing.title.ilike(like)) | (Listing.description.ilike(like))
        )

    query = query.order_by(Listing.listing_date.desc())
    listings = query.all()
    return jsonify([lst.to_dict() for lst in listings]), 200


@listings_bp.route("/api/listings/<listing_id>", methods=["GET"])
def api_get_listing(listing_id):
    """Return a single listing by ID as JSON."""
    listing = Listing.query.filter_by(id=listing_id, is_deleted=False).first()
    if not listing:
        return jsonify({"error": "Listing not found"}), 404
    return jsonify(listing.to_dict()), 200


@listings_bp.route("/api/listings", methods=["POST"])
def api_create_listing():
    """Create a new listing via API."""
    if "user_id" not in session:
        return jsonify({"error": "Authentication required"}), 401

    data = request.get_json() or {}
    str_data = {k: str(v).strip() for k, v in data.items()}
    errors = validate_listing(str_data)

    if errors:
        return jsonify({"errors": errors}), 400

    listing = Listing(
        title=str_data["title"],
        description=str_data["description"],
        price=str_data["price"],
        category=str_data["category"],
        condition=str_data["condition"],
        image_url=str_data.get("image_url", ""),
        seller_id=session["user_id"],
    )
    db.session.add(listing)
    db.session.commit()
    return jsonify(listing.to_dict()), 201


@listings_bp.route("/api/listings/<listing_id>", methods=["PUT"])
def api_update_listing(listing_id):
    """Update a listing via API - owner only."""
    if "user_id" not in session:
        return jsonify({"error": "Authentication required"}), 401

    listing = Listing.query.filter_by(id=listing_id, is_deleted=False).first()
    if not listing:
        return jsonify({"error": "Listing not found"}), 404
    if listing.seller_id != session["user_id"]:
        return jsonify({"error": "Forbidden"}), 403

    data = request.get_json() or {}
    str_data = {k: str(v).strip() for k, v in data.items()}
    errors = validate_listing(str_data)

    if errors:
        return jsonify({"errors": errors}), 400

    listing.title = str_data["title"]
    listing.description = str_data["description"]
    listing.price = str_data["price"]
    listing.category = str_data["category"]
    listing.condition = str_data["condition"]
    listing.image_url = str_data.get("image_url", listing.image_url)
    db.session.commit()
    return jsonify(listing.to_dict()), 200


@listings_bp.route("/api/listings/<listing_id>", methods=["DELETE"])
def api_delete_listing(listing_id):
    """Soft-delete a listing via API - owner only."""
    if "user_id" not in session:
        return jsonify({"error": "Authentication required"}), 401

    listing = Listing.query.filter_by(id=listing_id, is_deleted=False).first()
    if not listing:
        return jsonify({"error": "Listing not found"}), 404
    if listing.seller_id != session["user_id"]:
        return jsonify({"error": "Forbidden"}), 403

    listing.is_deleted = True
    db.session.commit()
    return jsonify({"message": "Listing deleted"}), 200


@listings_bp.route("/listings/<listing_id>/report", methods=["GET", "POST"])
@login_required
def report_listing(listing_id):
    """Report a listing as inappropriate."""
    from app.models import Report, REPORT_REASONS
    listing = Listing.query.filter_by(id=listing_id, is_deleted=False).first_or_404()

    if listing.seller_id == get_current_user_id():
        flash("You cannot report your own listing.", "danger")
        return redirect(url_for("listings.view_listing", listing_id=listing_id))

    if request.method == "GET":
        return render_template("listings/report.html",
                               listing=listing, reasons=REPORT_REASONS)

    reason = request.form.get("reason", "").strip()
    description = request.form.get("description", "").strip()

    if not reason or not description:
        flash("Both reason and description are required.", "danger")
        return render_template("listings/report.html",
                               listing=listing, reasons=REPORT_REASONS)

    from app.models import db
    report = Report(
        listing_id=listing_id,
        reporter_id=get_current_user_id(),
        reason=reason,
        description=description,
    )
    db.session.add(report)
    db.session.commit()
    flash("Report submitted. Thank you.", "success")
    return redirect(url_for("listings.view_listing", listing_id=listing_id))
