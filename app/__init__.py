"""Flask application factory.

INTEGRATION NOTE: The team repo already has a create_app() in this file
(Bhargavi's auth + Shafiya's listings blueprints registered there).
When merging, do NOT replace their factory — instead ADD these two lines:

    from .reviews import reviews_bp
    app.register_blueprint(reviews_bp)

Similarly, call db.init_db() only if their factory does not already do so.
"""
import os
from flask import Flask

from .db import init_db, init_app as db_init_app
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

    app.config.from_mapping(
        SECRET_KEY=os.environ.get('SECRET_KEY', 'dev-only-key-change-me'),
        DATABASE=os.environ.get('DATABASE', 'swaplah.db'),
        UPLOAD_FOLDER=os.environ.get('UPLOAD_FOLDER', 'uploads'),
        JWT_SECRET_KEY=os.environ.get('JWT_SECRET_KEY', 'dev-only-key-change-me'),
        JWT_EXP_SECONDS=int(os.environ.get('JWT_EXP_SECONDS', 3600)),
        INACTIVITY_TIMEOUT_SECONDS=int(os.environ.get('INACTIVITY_TIMEOUT_SECONDS', 1800)),
    )

    if test_config is not None:
        app.config.update(test_config)

    db_init_app(app)

    with app.app_context():
        init_db()

    app.register_blueprint(reviews_bp)
    app.register_blueprint(listings_bp)
    app.register_blueprint(core_bp)
    app.register_blueprint(offers_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(reports_bp)
    return app
