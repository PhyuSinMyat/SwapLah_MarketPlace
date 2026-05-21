from flask import Blueprint, request, jsonify
from app.models import Listing, db

bp = Blueprint("offers", __name__, url_prefix="/api/offers")

@bp.route("", methods=["POST"])
def submit_offer():
    data = request.json
    listing = Listing.query.get(data.get("listing_id"))
    if not listing or listing.deleted:
        return jsonify({"error": "Listing not found"}), 404

    # Example: swap or price offer
    offer_type = data.get("type")  # "price" or "swap"
    if offer_type == "swap" and not Listing.query.get(data.get("swap_item_id")):
        return jsonify({"error": "Swap item must exist"}), 400

    # For now, just simulate saving
    return jsonify({"message": "Offer submitted"}), 201
