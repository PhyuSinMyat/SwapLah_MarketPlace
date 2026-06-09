
"""Pytest configuration and shared fixtures."""

import os

import pytest

os.environ.setdefault("SECRET_KEY", "test-secret-key-for-testing-only")

from app import create_app, db
from app.models import User


@pytest.fixture()
def app():
    """Create a test Flask application."""
    test_app = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
    })

    with test_app.app_context():
        db.create_all()
        user = User(
            id="test-user-id",
            student_id="123456A",
            first_name="Test",
            last_name="User",
            display_name="Test User",
            email="test@nyp.edu.sg",
            contact_number="12345678",
            password_hash="unused",
        )
        db.session.add(user)
        db.session.commit()
        yield test_app
        db.drop_all()


@pytest.fixture()
def client(app):
    """Create a test client."""
    test_client = app.test_client()
    with test_client.session_transaction() as session:
        session["user_id"] = "test-user-id"
        session["display_name"] = "Test User"
        session["is_admin"] = False
    return test_client
