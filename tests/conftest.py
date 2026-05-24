
"""Pytest configuration and shared fixtures."""

import os

import pytest

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-testing-only")

from app import create_app, db


@pytest.fixture()
def app():
    """Create a test Flask application."""
    test_app = create_app()
    test_app.config['TESTING'] = True
    test_app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with test_app.app_context():
        db.create_all()
        yield test_app
        db.drop_all()


@pytest.fixture()
def client(app):
    """Create a test client."""
    return app.test_client()