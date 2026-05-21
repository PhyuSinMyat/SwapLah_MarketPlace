from flask import Blueprint, request, jsonify
from app.models import Listing, db

bp = Blueprint("listings", __name__, url_prefix="/api/listings")

@bp.route("", methods=["GET"])
def get_listings():
    listings = Listing.query.filter_by(deleted=False).all()
    return jsonify([{"id": l.id, "title": l.title} for l in listings])

@bp.route("", methods=["POST"])
def create_listing():
    data = request.json
    listing = Listing(**data)
    db.session.add(listing)
    db.session.commit()
    return jsonify({"id": listing.id, "title": listing.title}), 201
