"""Additional API coverage for listing endpoints."""
import os

import pytest

from app import create_app
from app.models import Listing, User, db

os.environ.setdefault("SECRET_KEY", "test-secret-key")


@pytest.fixture()
def app():
    """Create test Flask app with in-memory SQLite."""
    test_app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-secret-key",
    })
    with test_app.app_context():
        db.create_all()
        yield test_app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    """Return test client."""
    return app.test_client()


@pytest.fixture()
def listing(app):
    """Create a listing with a seller."""
    with app.app_context():
        seller = User(
            student_id="S1111111A",
            first_name="Extra",
            last_name="Seller",
            display_name="ExtraSeller",
            email="extra@nyp.edu.sg",
            contact_number="90000000",
            password_hash="hashed",
        )
        db.session.add(seller)
        db.session.flush()
        item = Listing(
            title="Detail Textbook",
            description="Detailed listing",
            price="12.00",
            category="Textbooks",
            condition="Good",
            seller_id=seller.id,
        )
        db.session.add(item)
        db.session.commit()
        return item.id


def test_listings_health_check(client):
    """Listing health endpoint returns ok."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_get_listing_detail(client, listing):
    """Existing listing detail returns serialized listing data."""
    response = client.get(f"/api/listings/{listing}")
    assert response.status_code == 200
    data = response.get_json()
    assert data["id"] == listing
    assert data["seller_display_name"] == "ExtraSeller"
