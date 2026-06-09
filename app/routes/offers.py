"""Offer routes and API endpoints for SwapLah."""
from flask import Blueprint, jsonify, request, session

from app.models import Listing, Offer, db

offers_bp = Blueprint("offers", __name__, url_prefix="/api/offers")


def _require_user():
    user_id = session.get("user_id")
    if not user_id:
        return None, (jsonify({"error": "Authentication required"}), 401)
    return user_id, None


@offers_bp.route("", methods=["GET"])
def list_offers():
    """Return offers for the current user."""
    user_id, error = _require_user()
    if error:
        return error

    offers = Offer.query.filter_by(buyer_id=user_id).order_by(Offer.created_at.desc()).all()
    return jsonify([offer.to_dict() for offer in offers]), 200


@offers_bp.route("", methods=["POST"])
def create_offer():
    """Create a cash or swap offer for a listing."""
    user_id, error = _require_user()
    if error:
        return error

    data = request.get_json() or {}
    listing_id = str(data.get("listing_id", "")).strip()
    offer_type = str(data.get("offer_type", "")).strip().lower()
    proposed_price = str(data.get("proposed_price", "")).strip() or None
    swap_listing_id = str(data.get("swap_listing_id", "")).strip() or None

    errors = []
    listing = db.session.get(Listing, listing_id) if listing_id else None
    if not listing or listing.is_deleted:
        errors.append("Listing not found")
    elif listing.seller_id == user_id:
        errors.append("You cannot make an offer on your own listing")
    if offer_type not in {"cash", "swap"}:
        errors.append("Invalid offer type")
    if offer_type == "cash" and not proposed_price:
        errors.append("Proposed price is required for cash offers")
    if offer_type == "swap" and not swap_listing_id:
        errors.append("Swap listing is required for swap offers")
    if errors:
        return jsonify({"errors": errors}), 400

    offer = Offer(
        listing_id=listing_id,
        buyer_id=user_id,
        offer_type=offer_type,
        proposed_price=proposed_price,
        swap_listing_id=swap_listing_id,
    )
    db.session.add(offer)
    db.session.commit()
    return jsonify(offer.to_dict()), 201


@offers_bp.route("/<offer_id>", methods=["PUT"])
def update_offer_status(offer_id):
    """Accept, reject, or cancel an offer."""
    user_id, error = _require_user()
    if error:
        return error

    offer = db.session.get(Offer, offer_id)
    if not offer:
        return jsonify({"error": "Offer not found"}), 404

    status = str((request.get_json() or {}).get("status", "")).strip().lower()
    if status not in {"accepted", "rejected", "cancelled"}:
        return jsonify({"error": "Invalid status"}), 400

    is_buyer = offer.buyer_id == user_id
    is_seller = offer.listing and offer.listing.seller_id == user_id
    if status == "cancelled" and not is_buyer:
        return jsonify({"error": "Forbidden"}), 403
    if status in {"accepted", "rejected"} and not is_seller:
        return jsonify({"error": "Forbidden"}), 403

    offer.status = status
    db.session.commit()
    return jsonify(offer.to_dict()), 200
