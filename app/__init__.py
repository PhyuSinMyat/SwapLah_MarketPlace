from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
import os

db = SQLAlchemy()
login_manager = LoginManager()

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.getenv("SECRET_KEY", "dev_secret")
    app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///swaplah.db"

    db.init_app(app)
    login_manager.init_app(app)

    # Register blueprints
    from app.routes import auth, listings, offers, reviews, admin
    app.register_blueprint(auth.bp)
    app.register_blueprint(listings.bp)
    app.register_blueprint(offers.bp)
    app.register_blueprint(reviews.bp)
    app.register_blueprint(admin.bp)

    return app

