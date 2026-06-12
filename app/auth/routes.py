"""Auth stubs for offers feature.

Minimal implementation to enable offers module.
Replace with full auth when available.
"""

from functools import wraps
from flask import request, jsonify

# In-memory token store (for testing only)
_active_tokens = {}


def require_auth(func):
    """Decorator to require authentication.

    Expects Authorization: Bearer <token> header.
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get('Authorization')

        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({"error": "Authentication required"}), 401

        token = auth_header.replace('Bearer ', '')

        if token not in _active_tokens:
            return jsonify({"error": "Invalid or expired token"}), 401

        return func(*args, **kwargs)

    return wrapper


def get_current_user_id():
    """Get current user ID from token.

    Returns:
        int: User ID from token
    """
    auth_header = request.headers.get('Authorization', '')
    token = auth_header.replace('Bearer ', '')
    return _active_tokens.get(token, 1)  # Default to user 1 for testing
