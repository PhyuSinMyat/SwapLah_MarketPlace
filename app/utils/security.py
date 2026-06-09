"""Security utilities for SwapLah."""
from functools import wraps
from flask import session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash


def hash_password(password):
    """Hash a password for storage."""
    return generate_password_hash(password)


def verify_password(hashed, password):
    """Verify a password against its hash."""
    return check_password_hash(hashed, password)


def get_current_user_id():
    """Get the current logged-in user ID from session."""
    return session.get('user_id')


def login_required(f):
    """Decorator to require login for a route."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function
