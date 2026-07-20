"""Flask application factory.

INTEGRATION NOTE: The team repo already has a create_app() in this file
(Bhargavi's auth + Shafiya's listings blueprints registered there).
When merging, do NOT replace their factory — instead ADD these two lines:

    from .reviews import reviews_bp
    app.register_blueprint(reviews_bp)

Similarly, call db.init_db() only if their factory does not already do so.
"""
import os
from datetime import timedelta
from flask import Flask, session

from .db import get_db, init_db, init_app as db_init_app
from .reviews import reviews_bp
from .listings import listings_bp
from .core import core_bp
from .offers import offers_bp
from .auth import auth_bp
from .admin import admin_bp
from .reports import reports_bp


def create_app(test_config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__, instance_relative_config=True)

    # Session lifetime (permanent session cookie) — defaults to 30 minutes.
    session_lifetime_seconds = int(os.environ.get('SESSION_PERMANENT_SECONDS', 1800))

    app.config.from_mapping(
        # A generated fallback avoids shipping a known signing key. Set stable
        # values through environment variables in deployed environments.
        SECRET_KEY=os.environ.get('SECRET_KEY') or os.urandom(32),
        DATABASE=os.environ.get('DATABASE', 'swaplah.db'),
        UPLOAD_FOLDER=os.environ.get('UPLOAD_FOLDER', 'uploads'),
        JWT_SECRET_KEY=os.environ.get('JWT_SECRET_KEY') or os.urandom(32),
        JWT_EXP_SECONDS=int(os.environ.get('JWT_EXP_SECONDS', 3600)),
        INACTIVITY_TIMEOUT_SECONDS=int(os.environ.get('INACTIVITY_TIMEOUT_SECONDS', 1800)),
        MAX_CONTENT_LENGTH=int(os.environ.get('MAX_CONTENT_LENGTH', 5 * 1024 * 1024)),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.environ.get('SESSION_COOKIE_SECURE', '').lower() == 'true',
        PERMANENT_SESSION_LIFETIME=timedelta(seconds=session_lifetime_seconds),
    )

    if test_config is not None:
        app.config.update(test_config)

    db_init_app(app)

    with app.app_context():
        init_db()

    @app.before_request
    def clear_inactive_session():
        """Reject a stale session after an account is removed or suspended."""
        user_id = session.get('user_id')
        if user_id is None:
            return None
        user = get_db().execute(
            'SELECT account_status FROM users WHERE id = ?', (user_id,)
        ).fetchone()
        if user is None or user['account_status'] != 'active':
            session.clear()
        return None

    app.register_blueprint(reviews_bp)
    app.register_blueprint(listings_bp)
    app.register_blueprint(core_bp)
    app.register_blueprint(offers_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(reports_bp)
    return app
