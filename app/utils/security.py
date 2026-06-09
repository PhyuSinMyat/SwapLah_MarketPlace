from werkzeug.security import generate_password_hash, check_password_hash
from flask import jsonify, session
from functools import wraps

def hash_password(password):
    return generate_password_hash(password)

def verify_password(password_hash, password):
    return check_password_hash(password_hash, password)

def get_current_user_id():
    return session.get("user_id")

def login_required(func):
    @wraps(func)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentication required"}), 401
        return func(*args, **kwargs)
    return decorated_function
