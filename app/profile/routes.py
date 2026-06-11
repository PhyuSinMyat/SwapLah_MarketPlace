"""Profile routes for SwapLah (US-05).

  GET /profile                   — show profile page (auth required)
  GET /login                     — login page stub (redirect target)
  PUT /api/profile/<user_id>     — update display_name and/or contact_number
"""

from flask import Blueprint, jsonify, make_response, redirect, render_template, request, url_for

from app.auth.routes import get_current_user_id, require_auth
from app.database import get_db
from app.profile.validators import (
    check_profile_ownership,
    enforce_immutable_fields,
    validate_contact_number,
    validate_display_name,
)

profile_bp = Blueprint("profile", __name__)


@profile_bp.route("/login", methods=["GET"])
def login_page():
    """Render the login page."""
    return render_template("login.html")


@profile_bp.route("/dashboard", methods=["GET"])
def dashboard_page():
    """Render the authenticated dashboard."""
    response = make_response(render_template("dashboard.html"))
    response.headers["Cache-Control"] = "no-store"
    return response


@profile_bp.route("/profile", methods=["GET"])
def profile_page():
    """Return the current user's profile page.

    Unauthenticated requests are redirected to /login (AC6 / TC-PRF-011).
    """
    user_id = get_current_user_id()
    if user_id is None:
        return redirect(url_for("profile.login_page"))

    # API clients that supply a Bearer token should receive JSON data.
    if request.headers.get("Authorization", "").startswith("Bearer "):
        conn = get_db()
        row = conn.execute(
            "SELECT id, student_id, email, display_name, contact_number "
            "FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if row is None:
            return jsonify({"error": "User not found."}), 404
        return jsonify({"user": dict(row)}), 200

    response = make_response(render_template("profile.html"))
    response.headers["Cache-Control"] = "no-store"
    return response


@profile_bp.route("/api/profile/<int:target_user_id>", methods=["PUT"])
@require_auth
def update_profile(target_user_id: int):
    """Update a user's mutable profile fields.

    Body (all optional):
        { "display_name": "...", "contact_number": "...", "email": "..." }

    Responses:
        200 — update persisted (AC1)
        400 — validation error (AC3, AC4)
        403 — immutable field / ownership violation (AC2, AC5)
        404 — target user not found
    """
    session_user_id = get_current_user_id()

    # AC5: cross-user ownership check
    owned, reason = check_profile_ownership(session_user_id, target_user_id)
    if not owned:
        return jsonify({"error": reason}), 403

    conn = get_db()
    row = conn.execute(
        "SELECT id, student_id, email, display_name, contact_number "
        "FROM users WHERE id = ?",
        (target_user_id,),
    ).fetchone()
    if row is None:
        return jsonify({"error": "User not found."}), 404

    data = request.get_json(silent=True) or {}

    # AC2: immutable field check
    safe, reason = enforce_immutable_fields(data, row["email"], row["student_id"])
    if not safe:
        return jsonify({"error": reason}), 403

    updates = {}

    # AC3: display_name validation
    if "display_name" in data:
        valid, reason = validate_display_name(data["display_name"])
        if not valid:
            return jsonify({"error": reason}), 400
        updates["display_name"] = data["display_name"].strip()

    # AC4: contact_number validation
    if "contact_number" in data:
        valid, reason = validate_contact_number(data["contact_number"])
        if not valid:
            return jsonify({"error": reason}), 400
        updates["contact_number"] = data["contact_number"].strip()

    if updates:
        set_clause = ", ".join(f"{col} = ?" for col in updates)
        values = list(updates.values()) + [target_user_id]
        conn.execute(
            f"UPDATE users SET {set_clause} WHERE id = ?", values  # noqa: S608
        )
        conn.commit()

    # Fetch updated row
    updated = conn.execute(
        "SELECT id, student_id, email, display_name, contact_number "
        "FROM users WHERE id = ?",
        (target_user_id,),
    ).fetchone()

    return jsonify({"user": dict(updated)}), 200
