"""Offers and transactions routes for SwapLah.

POST /api/offers              — Submit a price or swap offer
GET  /api/offers/listing/<id> — View pending offers for a listing (seller only)
PUT  /api/offers/<id>/accept  — Accept an offer (seller only)
PUT  /api/offers/<id>/reject  — Reject an offer (seller only)
GET  /api/transactions        — View transaction history
"""

from flask import Blueprint, jsonify, request
from app.auth.routes import require_auth, get_current_user_id
from app.database import get_db
from app.offers.validators import (
    validate_price_offer,
    validate_swap_listing_id,
    validate_offer_ownership,
    validate_offer_type
)

offers_bp = Blueprint("offers", __name__)


def _validate_listing(listing_id, buyer_id, conn):
    """Validate listing exists, is active, and user can make offers on it.

    Returns: (listing, error_response)
        - (listing_row, None) if valid
        - (None, (json_response, status_code)) if invalid
    """
    listing = conn.execute(
        "SELECT id, seller_id, is_deleted FROM listings WHERE id = ?",
        (listing_id,)
    ).fetchone()

    if not listing or listing["is_deleted"]:
        return None, (jsonify({"error": "Listing not found"}), 404)

    is_valid, error = validate_offer_ownership(listing["seller_id"], buyer_id)
    if not is_valid:
        return None, (jsonify({"error": error}), 403)

    accepted_offer = conn.execute(
        "SELECT id FROM offers WHERE listing_id = ? AND status = 'accepted'",
        (listing_id,)
    ).fetchone()

    if accepted_offer:
        return None, (jsonify({
            "error": "This listing is no longer available for offers"
        }), 409)

    return listing, None


def _handle_price_offer(listing_id, buyer_id, price_offer, conn):
    """Create a price offer."""
    is_valid, error = validate_price_offer(price_offer)
    if not is_valid:
        return jsonify({"error": error}), 400

    cursor = conn.execute(
        """INSERT INTO offers
           (listing_id, buyer_id, offer_type, price_offer, status)
           VALUES (?, ?, 'price', ?, 'pending')""",
        (listing_id, buyer_id, float(price_offer))
    )
    conn.commit()

    return jsonify({
        "message": "Price offer submitted successfully",
        "offer_id": cursor.lastrowid,
        "offer_type": "price",
        "price_offer": float(price_offer)
    }), 201


def _get_buyer_listings(buyer_id, conn):
    """Get list of buyer's active listing IDs."""
    rows = conn.execute(
        "SELECT id FROM listings WHERE seller_id = ? AND is_deleted = 0",
        (buyer_id,)
    ).fetchall()
    return [row["id"] for row in rows]


def _validate_swap_listing(swap_listing_id, buyer_id, buyer_listings, conn):
    """Validate swap listing is owned and active."""
    if not buyer_listings:
        return jsonify({
            "error": "You must have at least one active listing to propose a swap"
        }), 400

    is_valid, error = validate_swap_listing_id(swap_listing_id, buyer_listings)
    if not is_valid:
        return jsonify({"error": error}), 400

    swap_listing = conn.execute(
        "SELECT is_deleted FROM listings WHERE id = ? AND seller_id = ?",
        (int(swap_listing_id), buyer_id)
    ).fetchone()

    if not swap_listing or swap_listing["is_deleted"]:
        return jsonify({
            "error": "The item you are offering is no longer active"
        }), 400

    return None


def _handle_swap_offer(listing_id, buyer_id, swap_listing_id, conn):
    """Create a swap offer."""
    buyer_listings = _get_buyer_listings(buyer_id, conn)

    error_response = _validate_swap_listing(
        swap_listing_id, buyer_id, buyer_listings, conn
    )
    if error_response:
        return error_response

    cursor = conn.execute(
        """INSERT INTO offers
           (listing_id, buyer_id, offer_type, swap_listing_id, status)
           VALUES (?, ?, 'swap', ?, 'pending')""",
        (listing_id, buyer_id, int(swap_listing_id))
    )
    conn.commit()

    return jsonify({
        "message": "Swap offer submitted successfully",
        "offer_id": cursor.lastrowid,
        "offer_type": "swap",
        "swap_listing_id": int(swap_listing_id)
    }), 201


@offers_bp.route("/offers", methods=["POST"])
@require_auth
def submit_offer():
    """Submit a price or swap offer (US-02, US-03).

    All 21 acceptance criteria covered.
    """
    data = request.get_json(silent=True) or {}
    buyer_id = get_current_user_id()
    conn = get_db()

    listing_id = data.get("listing_id")
    if not listing_id:
        return jsonify({"error": "Listing ID is required"}), 400

    offer_type = data.get("offer_type", "").strip()
    is_valid, error = validate_offer_type(offer_type)
    if not is_valid:
        return jsonify({"error": error}), 400

    offer_type = offer_type.lower()

    listing, error_response = _validate_listing(listing_id, buyer_id, conn)
    if error_response:
        return error_response

    if offer_type == "price":
        price_offer = data.get("price_offer")
        return _handle_price_offer(listing_id, buyer_id, price_offer, conn)
    else:
        swap_listing_id = data.get("swap_listing_id")
        return _handle_swap_offer(listing_id, buyer_id, swap_listing_id, conn)


# Additional routes will be added in subsequent steps
