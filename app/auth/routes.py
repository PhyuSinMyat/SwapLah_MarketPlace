"""Authentication routes for SwapLah.

  POST /api/auth/login          — issue a session token
  POST /api/auth/logout         — invalidate the session token (US-25)
  GET  /api/auth/listings/new   — protected sample route for logout tests
  GET  /api/auth/status         — return authenticated user (test helper)
"""

import hashlib
import os
import time

from flask import Blueprint, jsonify, redirect, request, url_for

auth_bp = Blueprint("auth", __name__)

# ---------------------------------------------------------------------------
# In-process token store: token -> {"user_id": int, "expires_at": float}
# Intentionally module-level so tests can inspect and reset it.
# ---------------------------------------------------------------------------
_active_tokens: dict = {}

SESSION_LIFETIME = 1800  # 30 minutes


def _generate_token() -> str:
    return hashlib.sha256(os.urandom(32)).hexdigest()


def get_current_user_id():
    """Extract and validate the Bearer token from the current request.

    Returns the user_id (int) if valid and not expired, else None.
    """
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None
    token = auth_header[len("Bearer "):]
    record = _active_tokens.get(token)
    if record is None:
        return None
    if time.time() > record["expires_at"]:
        del _active_tokens[token]
        return None
    return record["user_id"]


def require_auth(f):
    """Decorator that returns 401 when no valid session token is present."""
    from functools import wraps

    @wraps(f)
    def wrapper(*args, **kwargs):
        if get_current_user_id() is None:
            return jsonify({"error": "Unauthorised. Please log in."}), 401
        return f(*args, **kwargs)

    return wrapper


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@auth_bp.route("/login", methods=["POST"])
def login():
    """Authenticate a student and return a session token.

    Body: { "email": "...", "password": "..." }
    """
    from app.database import get_db, hash_password

    data = request.get_json(silent=True) or {}
    email = data.get("email", "").strip()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    conn = get_db()
    row = conn.execute(
        "SELECT id, password_hash FROM users WHERE email = ?", (email,)
    ).fetchone()

    if row is None or row["password_hash"] != hash_password(password):
        return jsonify({"error": "Invalid email or password."}), 401

    token = _generate_token()
    _active_tokens[token] = {
        "user_id": row["id"],
        "expires_at": time.time() + SESSION_LIFETIME,
    }
    user_row = conn.execute(
        "SELECT id, student_id, email, display_name, contact_number "
        "FROM users WHERE id = ?",
        (row["id"],),
    ).fetchone()

    return jsonify({"token": token, "user": dict(user_row)}), 200


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Invalidate the current session token (US-25).

    Authorization: Bearer <token>

    Responses:
        200 — logged out
        401 — no active session
    """
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return jsonify({"error": "No active session."}), 401

    token = auth_header[len("Bearer "):]
    if token not in _active_tokens:
        return jsonify({"error": "No active session."}), 401

    del _active_tokens[token]
    return jsonify({"message": "Logged out successfully."}), 200


@auth_bp.route("/listings/new", methods=["GET"])
@require_auth
def new_listing():
    """Protected route used by TC-LGT-002 and TC-LGT-003."""
    return jsonify({"message": "New listing form data."}), 200


@auth_bp.route("/status", methods=["GET"])
@require_auth
def status():
    """Return the authenticated user's data (test helper)."""
    from app.database import get_db

    user_id = get_current_user_id()
    conn = get_db()
    row = conn.execute(
        "SELECT id, student_id, email, display_name, contact_number "
        "FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if row is None:
        return jsonify({"error": "User not found."}), 404
    return jsonify({"user": dict(row)}), 200
