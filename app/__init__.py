"""SwapLah application factory."""

import os

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()
login_manager = LoginManager()


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)

    secret = os.getenv("SECRET_KEY")
    if not secret:
        raise RuntimeError("SECRET_KEY environment variable is not set.")
    app.config['SECRET_KEY'] = secret
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
        "DATABASE_URL", "sqlite:///swaplah.db"
    )

    db.init_app(app)
    login_manager.init_app(app)

    with app.app_context():
        from app.routes import auth, listings, offers, reviews, admin
        app.register_blueprint(auth.bp)
        app.register_blueprint(listings.bp)
        app.register_blueprint(offers.bp)
        app.register_blueprint(reviews.bp)
        app.register_blueprint(admin.bp)

        db.create_all()

    return app
