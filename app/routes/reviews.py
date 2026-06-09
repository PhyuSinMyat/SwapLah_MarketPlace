"""Review routes for SwapLah."""
from flask import Blueprint, jsonify, request

bp = Blueprint("reviews", __name__, url_prefix="/api/reviews")


@bp.route("", methods=["POST"])
def leave_review():
    data = request.get_json() or {}
    if not data.get("transaction_complete", False):
        return jsonify({"error": "Cannot review incomplete transaction"}), 400

    return jsonify({
        "message": "Review submitted",
        "rating": data.get("rating"),
        "comment": data.get("comment"),
    }), 201


@bp.route("/<user_id>", methods=["GET"])
def get_reviews(user_id):
    return jsonify([
        {"rating": 5, "comment": "Great seller!"},
        {"rating": 4, "comment": "Smooth transaction"},
    ])
