"""SwapLah Flask application factory."""

import logging

from flask import Flask

from app.auth.routes import auth_bp
from app.profile.routes import profile_bp
from app.offers.routes import offers_bp


def create_app(config: dict | None = None) -> Flask:
    """Create and configure the Flask application."""
    flask_app = Flask(__name__)
    flask_app.config["SECRET_KEY"] = "dev-secret-key"
    flask_app.config["TESTING"] = False

    if config:
        flask_app.config.update(config)

    flask_app.register_blueprint(auth_bp, url_prefix="/api/auth")
    flask_app.register_blueprint(profile_bp)
    flask_app.register_blueprint(offers_bp, url_prefix="/api")
    logging.basicConfig(level=logging.INFO)   # so login log lines show in CI

    def _no_store(response):
        response.headers["Cache-Control"] = (
            "no-store, no-cache, must-revalidate, max-age=0"
        )
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    flask_app.after_request(_no_store)
    return flask_app
