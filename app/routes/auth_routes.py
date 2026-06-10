from flask import Blueprint, jsonify, request, session, redirect, url_for
from app.services.auth_service import register_user
from app.services.profile_service import get_profile

auth_bp    = Blueprint("auth",    __name__)
profile_bp = Blueprint("profile", __name__)


# ---------------------------------------------------------------------------
# Auth guard helper
# ---------------------------------------------------------------------------

def _require_login():
    """Return (user_id, None) or (None, 401 response)."""
    user_id = session.get("user_id")
    if not user_id:
        return None, (jsonify({"error": "Unauthorised. Please log in."}), 401)
    return user_id, None


# ===========================================================================
# US-01  POST /api/register   and   GET /register
# ===========================================================================

@auth_bp.route("/register", methods=["GET"])
def register_page():
    """AC8 — redirect already-authenticated users away from /register."""
    if session.get("user_id"):
        return redirect(url_for("auth.dashboard"))
    # Render registration template (template rendering handled separately)
    return "Register page", 200


@auth_bp.route("/api/register", methods=["POST"])
def api_register():
    """
    Create a new user account.

    AC1  — valid submission → 201, redirect hint to /login
    AC2  — duplicate email → 409
    AC3  — duplicate student_id → 409
    AC4  — non-NYP email → 400
    AC5  — blank field → 400 with field-specific message
    AC6  — short password → 400
    AC8  — already logged in → 302 (handled on GET /register)
    """
    data = request.get_json(silent=True) or {}

    try:
        user = register_user(data)
        return jsonify({
            "message": "Account created successfully. Please log in.",
            "user": user,
            "redirect": "/login",
        }), 201

    except RuntimeError as exc:
        # Duplicate email / student_id (AC2, AC3)
        return jsonify({"error": str(exc)}), 409

    except ValueError as exc:
        # Validation failures (AC4, AC5, AC6)
        return jsonify({"error": str(exc)}), 400


# ===========================================================================
# US-04  GET /profile   and   GET /profile/<user_id>
# ===========================================================================

@profile_bp.route("/profile", methods=["GET"])
@profile_bp.route("/profile/<int:target_user_id>", methods=["GET"])
def view_profile(target_user_id: int = None):
    """
    Return the logged-in user's own profile.

    AC1  — HTTP 200 + all required fields (no password)
    AC2  — data read from DB, not cache
    AC3  — password / password_hash never included in response
    AC4  — unauthenticated → 401
    AC5  — accessing another user's profile → 403
    """
    user_id, err = _require_login()
    if err:
        return err                       # AC4

    # Default to own profile when no target supplied
    if target_user_id is None:
        target_user_id = user_id

    try:
        profile = get_profile(
            requesting_user_id=user_id,
            target_user_id=target_user_id,
        )
        return jsonify({"profile": profile}), 200

    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403   # AC5

    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@auth_bp.route("/dashboard", methods=["GET"])
def dashboard():
    return jsonify({"message": "Dashboard"}), 200
