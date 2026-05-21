from flask import Blueprint, request, jsonify
from app.models import db

bp = Blueprint("reviews", __name__, url_prefix="/api/reviews")

@bp.route("", methods=["POST"])
def leave_review():
    data = request.json
    transaction_complete = data.get("transaction_complete", False)

    if not transaction_complete:
        return jsonify({"error": "Cannot review incomplete transaction"}), 400

    # Save review (simplified)
    return jsonify({
        "message": "Review submitted",
        "rating": data.get("rating"),
        "comment": data.get("comment")
    }), 201

@bp.route("/<user_id>", methods=["GET"])
def get_reviews(user_id):
    # Normally query DB for reviews
    return jsonify([
        {"rating": 5, "comment": "Great seller!"},
        {"rating": 4, "comment": "Smooth transaction"}
    ])
