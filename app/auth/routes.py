"""Authentication routes for SwapLah.

  POST /api/auth/login          — issue a session token
  POST /api/auth/logout         — invalidate the session token (US-25)
  GET  /api/auth/listings/new   — protected sample route for logout tests
  GET  /api/auth/status         — return authenticated user (test helper)
"""

import hashlib
import logging
import os
import time

from flask import Blueprint, jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash

auth_bp = Blueprint("auth", __name__)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# In-process token store: token -> {"user_id": int, "expires_at": float}
# Intentionally module-level so tests can inspect and reset it.
# ---------------------------------------------------------------------------
_active_tokens: dict = {}

SESSION_LIFETIME = 1800  # 30 minutes


def _generate_token() -> str:
    return hashlib.sha256(os.urandom(32)).hexdigest()


def get_current_user_id():
    """Return the authenticated user id from the browser session or Bearer token.

    Browser UI requests use Flask's signed session cookie. API clients and
    tests may use ``Authorization: Bearer <token>``.
    """
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[len("Bearer "):]
        record = _active_tokens.get(token)
        if record is None:
            return None
        if time.time() > record["expires_at"]:
            del _active_tokens[token]
            return None
        return record["user_id"]

    return session.get("user_id")


def _password_matches(stored_hash: str, password: str) -> bool:
    """Return True for supported password hash formats.

    Existing tests and seed data use the project's legacy SHA-256 helper, while
    some Flask fixtures commonly use Werkzeug hashes. Supporting both keeps
    login deterministic across API and Selenium test setup.
    """
    from app.database import hash_password

    if stored_hash == hash_password(password):
        return True

    try:
        return check_password_hash(stored_hash, password)
    except ValueError:
        return False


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
    from app.database import get_db

    data = request.get_json(silent=True) or {}
    email = (data.get("email") or data.get("username") or "").strip().lower()
    password = data.get("password", "")
    log.debug("login attempt: email=%r payload_keys=%s", email, sorted(data.keys()))

    if not email or not password:
        log.warning(
            "login failed: missing email or password payload keys=%s",
            sorted(data.keys()),
        )
        return jsonify({"error": "Email and password are required."}), 400

    conn = get_db()
    row = conn.execute(
        "SELECT id, password_hash FROM users "
        "WHERE lower(email) = ? OR lower(student_id) = ?",
        (email, email),
    ).fetchone()

    if row is None:
        log.warning("login failed: no user matched %r", email)
        return jsonify({"error": "Invalid email or password."}), 401
    if not _password_matches(row["password_hash"], password):
        log.warning("login failed: bad password for user_id=%s", row["id"])
        return jsonify({"error": "Invalid email or password."}), 401

    token = _generate_token()
    _active_tokens[token] = {
        "user_id": row["id"],
        "expires_at": time.time() + SESSION_LIFETIME,
    }
    session.clear()
    session["user_id"] = row["id"]

    user_row = conn.execute(
        "SELECT id, student_id, email, display_name, contact_number "
        "FROM users WHERE id = ?",
        (row["id"],),
    ).fetchone()

    log.info("login ok: user_id=%s", row["id"])
    return jsonify({"token": token, "user": dict(user_row)}), 200


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Invalidate the current session token (US-25).

    Authorization: Bearer <token>

    Responses:
        200 — logged out
        401 — no active session
    """
    had_session = session.get("user_id") is not None
    session.clear()

    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        if had_session:
            return jsonify({"message": "Logged out successfully."}), 200
        return jsonify({"error": "No active session."}), 401

    token = auth_header[len("Bearer "):]
    if token not in _active_tokens:
        if had_session:
            return jsonify({"message": "Logged out successfully."}), 200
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