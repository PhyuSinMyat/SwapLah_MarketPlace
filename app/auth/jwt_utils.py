"""JWT helpers for US-31 (login) and US-34 (logout).

This is a parallel authentication mechanism alongside the existing
session-based auth in routes.py (require_auth / get_current_user_id).
Nothing here touches the session-protected routes.
"""
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, jsonify, request

from app.db import get_db


def generate_access_token(user):
    """Build a signed JWT for *user* (a sqlite3.Row from the users table).

    Returns (token, jti, expires_at) so the caller can also blacklist it
    later without re-decoding.
    """
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(seconds=current_app.config['JWT_EXP_SECONDS'])
    jti = uuid.uuid4().hex
    role = 'admin' if user['is_admin'] else 'student'

    payload = {
        'user_id': user['id'],
        'email': user['email'],
        'role': role,
        'jti': jti,
        'iat': now,
        'exp': expires_at,
    }
    token = jwt.encode(payload, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')
    return token, jti, expires_at


def _extract_bearer_token():
    """Return the raw token from the Authorization header, or None."""
    header = request.headers.get('Authorization', '')
    if not header.startswith('Bearer '):
        return None
    return header[len('Bearer '):].strip() or None


def is_blacklisted(jti):
    db = get_db()
    row = db.execute(
        'SELECT 1 FROM token_blacklist WHERE jti = ?', (jti,)
    ).fetchone()
    return row is not None


def blacklist_token(jti, user_id, exp_timestamp):
    """Record *jti* as revoked. *exp_timestamp* is the JWT's numeric `exp` claim."""
    expires_at = datetime.fromtimestamp(exp_timestamp, tz=timezone.utc)
    db = get_db()
    db.execute(
        'INSERT OR IGNORE INTO token_blacklist (jti, user_id, expires_at) VALUES (?, ?, ?)',
        (jti, user_id, expires_at.strftime('%Y-%m-%d %H:%M:%S')),
    )
    db.commit()


def require_jwt(func):
    """Decorator enforcing a valid, non-blacklisted Bearer JWT.

    On success, the decoded payload is available via `g.jwt_payload`.
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        token = _extract_bearer_token()
        if not token:
            return jsonify({'message': 'Authorization token is required.'}), 401

        try:
            payload = jwt.decode(
                token, current_app.config['JWT_SECRET_KEY'], algorithms=['HS256']
            )
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token has expired.'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Invalid or expired token.'}), 401

        if is_blacklisted(payload.get('jti')):
            return jsonify({'message': 'Invalid or expired token.'}), 401

        g.jwt_payload = payload
        return func(*args, **kwargs)

    return wrapper
