"""SwapLah application factory."""

import ast
import os

from flask import Flask
from flask_login import LoginManager
from app.models import db

if not hasattr(ast, "Str"):
    class _CompatStr(ast.Constant):
        def __init__(self, s=""):
            super().__init__(value=s)
            self.s = s

    ast.Str = _CompatStr

login_manager = LoginManager()


def create_app(config=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)

    secret = os.getenv("SECRET_KEY")
    if not secret:
        raise RuntimeError("SECRET_KEY environment variable is not set.")
    app.config['SECRET_KEY'] = secret
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
        "DATABASE_URL", "sqlite:///swaplah.db"
    )
    if config:
        app.config.update(config)

    db.init_app(app)
    login_manager.init_app(app)

    with app.app_context():
        from app.routes import auth, listings, offers, reviews, admin
        app.register_blueprint(auth.auth_bp)
        app.register_blueprint(listings.listings_bp)
        app.register_blueprint(offers.offers_bp)
        app.register_blueprint(reviews.bp)
        app.register_blueprint(admin.bp)

        db.create_all()

    return app
