from flask import Blueprint, jsonify, request
from app.models import User, Listing, db

bp = Blueprint("admin", __name__, url_prefix="/admin")

@bp.route("/users", methods=["GET"])
def list_users():
    users = User.query.all()
    return jsonify([{"id": u.id, "email": u.email, "active": u.is_active} for u in users])

@bp.route("/users/<int:user_id>/toggle", methods=["PUT"])
def toggle_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    user.is_active = not user.is_active
    db.session.commit()
    return jsonify({"message": "User status updated", "active": user.is_active})

@bp.route("/reports", methods=["GET"])
def view_reports():
    # Placeholder: would query reports table
    return jsonify([{"listing_id": 1, "reason": "Inappropriate content"}])

@bp.route("/listings/<int:listing_id>/delete", methods=["DELETE"])
def delete_listing(listing_id):
    listing = Listing.query.get(listing_id)
    if not listing:
        return jsonify({"error": "Listing not found"}), 404
    listing.deleted = True
    db.session.commit()
    return jsonify({"message": "Listing deleted"})
