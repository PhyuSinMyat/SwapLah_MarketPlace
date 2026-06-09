"""Admin routes for SwapLah."""
from flask import Blueprint, jsonify

from app.models import Listing, User, db

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/users", methods=["GET"])
def list_users():
    users = User.query.all()
    return jsonify([{"id": user.id, "email": user.email, "active": user.is_active} for user in users])


@bp.route("/users/<user_id>/toggle", methods=["PUT"])
def toggle_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    user.is_active = not user.is_active
    db.session.commit()
    return jsonify({"message": "User status updated", "active": user.is_active})


@bp.route("/reports", methods=["GET"])
def view_reports():
    return jsonify([{"listing_id": 1, "reason": "Inappropriate content"}])


@bp.route("/listings/<listing_id>/delete", methods=["DELETE"])
def delete_listing(listing_id):
    listing = db.session.get(Listing, listing_id)
    if not listing:
        return jsonify({"error": "Listing not found"}), 404
    listing.is_deleted = True
    db.session.commit()
    return jsonify({"message": "Listing deleted"})
