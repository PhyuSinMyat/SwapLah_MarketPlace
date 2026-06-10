from flask import Flask
from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_mapping(
        SECRET_KEY="dev",
        SQLALCHEMY_DATABASE_URI="sqlite:///swaplah.db",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    if config:
        app.config.update(config)

    db.init_app(app)

    with app.app_context():
        # Ensure models and routes are imported before DB initialization.
        from app.models.user import User  # noqa: F401
        from app.routes.auth_routes import auth_bp, profile_bp

        app.register_blueprint(auth_bp)
        app.register_blueprint(profile_bp)

    return app
