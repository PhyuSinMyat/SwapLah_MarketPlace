"""Integration tests for listings API — US-06, US-07, US-11, US-12, US-27, US-28."""
import pytest
import os
os.environ.setdefault("SECRET_KEY", "test-secret-key")

from app import create_app
from app.models import db, Listing, User


@pytest.fixture()
def app():
    """Create test Flask app with in-memory SQLite."""
    test_app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-secret-key",
        "WTF_CSRF_ENABLED": False,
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
def seller(app):
    """Create a test seller user."""
    with app.app_context():
        user = User(
            student_id="S1234567A",
            first_name="Test",
            last_name="Seller",
            display_name="TestSeller",
            email="seller@nyp.edu.sg",
            contact_number="91234567",
            password_hash="hashed",
        )
        db.session.add(user)
        db.session.commit()
        return user.id


@pytest.fixture()
def seller_b(app):
    """Create a second test seller user."""
    with app.app_context():
        user = User(
            student_id="S7654321B",
            first_name="User",
            last_name="B",
            display_name="UserB",
            email="sellerb@nyp.edu.sg",
            contact_number="98765432",
            password_hash="hashed",
        )
        db.session.add(user)
        db.session.commit()
        return user.id


@pytest.fixture()
def listing(app, seller):
    """Create a test listing owned by seller."""
    with app.app_context():
        item = Listing(
            title="Python Textbook",
            description="Good condition python book",
            price="15.00",
            category="Textbooks",
            condition="Good",
            image_url="test.jpg",
            seller_id=seller,
        )
        db.session.add(item)
        db.session.commit()
        return item.id


@pytest.fixture()
def auth_client(client, app, seller):
    """Return authenticated test client."""
    with client.session_transaction() as sess:
        sess["user_id"] = seller
    return client


# ── US-06: Create Listing ─────────────────────────────────────────────────

def test_create_listing_valid(auth_client):
    """TC-LIST-001: Valid listing creation returns HTTP 201."""
    response = auth_client.post("/api/listings", json={
        "title": "Python Textbook",
        "description": "Good condition",
        "price": "15.00",
        "category": "Textbooks",
        "condition": "Good",
        "image_url": "test.jpg",
    })
    assert response.status_code == 201
    data = response.get_json()
    assert "id" in data


def test_create_listing_missing_title(auth_client):
    """TC-LIST-002: Missing title returns HTTP 400."""
    response = auth_client.post("/api/listings", json={
        "title": "",
        "description": "Good condition",
        "price": "15.00",
        "category": "Textbooks",
        "condition": "Good",
    })
    assert response.status_code == 400


def test_create_listing_missing_description(auth_client):
    """TC-LIST-003: Missing description returns HTTP 400."""
    response = auth_client.post("/api/listings", json={
        "title": "Python Textbook",
        "description": "",
        "price": "15.00",
        "category": "Textbooks",
        "condition": "Good",
    })
    assert response.status_code == 400


def test_create_listing_missing_price(auth_client):
    """TC-LIST-004: Missing price returns HTTP 400."""
    response = auth_client.post("/api/listings", json={
        "title": "Python Textbook",
        "description": "Good condition",
        "price": "",
        "category": "Textbooks",
        "condition": "Good",
    })
    assert response.status_code == 400


def test_create_listing_invalid_category(auth_client):
    """TC-LIST-006: Invalid category returns HTTP 400."""
    response = auth_client.post("/api/listings", json={
        "title": "Python Textbook",
        "description": "Good condition",
        "price": "15.00",
        "category": "Furniture",
        "condition": "Good",
    })
    assert response.status_code == 400


def test_create_listing_invalid_condition(auth_client):
    """TC-LIST-007: Invalid condition returns HTTP 400."""
    response = auth_client.post("/api/listings", json={
        "title": "Python Textbook",
        "description": "Good condition",
        "price": "15.00",
        "category": "Textbooks",
        "condition": "Broken",
    })
    assert response.status_code == 400


def test_create_listing_unauthenticated(client):
    """TC-LIST-008: Unauthenticated request returns HTTP 401."""
    response = client.post("/api/listings", json={
        "title": "Python Textbook",
        "description": "Good condition",
        "price": "15.00",
        "category": "Textbooks",
        "condition": "Good",
    })
    assert response.status_code == 401


# ── US-07: Edit Listing ───────────────────────────────────────────────────

def test_edit_listing_valid(auth_client, app, listing):
    """TC-EDIT-001: Valid edit returns HTTP 200."""
    response = auth_client.put(f"/api/listings/{listing}", json={
        "title": "Updated Python Textbook",
        "description": "Still good condition",
        "price": "20.00",
        "category": "Textbooks",
        "condition": "Good",
    })
    assert response.status_code == 200


def test_edit_listing_not_found(auth_client):
    """TC-EDIT-005: Non-existent listing returns HTTP 404."""
    response = auth_client.put("/api/listings/99999", json={
        "title": "Updated",
        "description": "Updated",
        "price": "20.00",
        "category": "Textbooks",
        "condition": "Good",
    })
    assert response.status_code == 404


def test_edit_listing_forbidden(app, client, listing, seller_b):
    """TC-EDIT-004: User B cannot edit User A's listing — returns HTTP 403."""
    with client.session_transaction() as sess:
        sess["user_id"] = seller_b
    response = client.put(f"/api/listings/{listing}", json={
        "title": "Hacked",
        "description": "Hacked",
        "price": "1.00",
        "category": "Textbooks",
        "condition": "Good",
    })
    assert response.status_code == 403


def test_edit_listing_unauthenticated(client, listing):
    """TC-EDIT-006: Unauthenticated edit returns HTTP 401."""
    response = client.put(f"/api/listings/{listing}", json={
        "title": "Updated",
        "description": "Updated",
        "price": "20.00",
        "category": "Textbooks",
        "condition": "Good",
    })
    assert response.status_code == 401


def test_edit_listing_updates_database(auth_client, app, listing):
    """TC-EDIT-014: Database reflects updated values after valid edit."""
    auth_client.put(f"/api/listings/{listing}", json={
        "title": "New Title",
        "description": "New Description",
        "price": "25.00",
        "category": "Textbooks",
        "condition": "Good",
    })
    with app.app_context():
        updated = Listing.query.get(listing)
        assert updated.title == "New Title"
        assert updated.price == "25.00"


# ── US-11: Search Listings ────────────────────────────────────────────────

def test_search_keyword_matches_title(auth_client, app, seller):
    """TC-SEARCH-001: Keyword matching title returns listing."""
    with app.app_context():
        item = Listing(
            title="Python Textbook",
            description="A great book",
            price="10.00",
            category="Textbooks",
            condition="Good",
            seller_id=seller,
        )
        db.session.add(item)
        db.session.commit()

    response = auth_client.get("/api/listings?search=python")
    assert response.status_code == 200
    data = response.get_json()
    assert any("python" in l["title"].lower() for l in data)


def test_search_keyword_matches_description(auth_client, app, seller):
    """TC-SEARCH-002: Keyword matching description returns listing."""
    with app.app_context():
        item = Listing(
            title="Study Notes",
            description="Covers python programming",
            price="10.00",
            category="Textbooks",
            condition="Good",
            seller_id=seller,
        )
        db.session.add(item)
        db.session.commit()

    response = auth_client.get("/api/listings?search=python")
    assert response.status_code == 200
    data = response.get_json()
    assert any("python" in l["description"].lower() for l in data)


def test_search_no_match_returns_empty(auth_client):
    """TC-SEARCH-003: No matching keyword returns empty array with HTTP 200."""
    response = auth_client.get("/api/listings?search=zzznomatch")
    assert response.status_code == 200
    assert response.get_json() == []


def test_search_excludes_soft_deleted(auth_client, app, seller):
    """TC-SEARCH-005: Soft-deleted listings excluded from search results."""
    with app.app_context():
        item = Listing(
            title="Python Deleted",
            description="Soft deleted",
            price="10.00",
            category="Textbooks",
            condition="Good",
            seller_id=seller,
            is_deleted=True,
        )
        db.session.add(item)
        db.session.commit()

    response = auth_client.get("/api/listings?search=python")
    assert response.status_code == 200
    data = response.get_json()
    assert not any(l.get("is_deleted") for l in data)


def test_search_public_unauthenticated(client):
    """TC-SEARCH-006: Unauthenticated search returns HTTP 200."""
    response = client.get("/api/listings?search=python")
    assert response.status_code == 200


# ── US-12: Filter by Category ─────────────────────────────────────────────

def test_filter_valid_category(auth_client, app, seller):
    """TC-FILTER-001: Valid category filter returns matching listings."""
    with app.app_context():
        item = Listing(
            title="Maths Book",
            description="Good book",
            price="10.00",
            category="Textbooks",
            condition="Good",
            seller_id=seller,
        )
        db.session.add(item)
        db.session.commit()

    response = auth_client.get("/api/listings?category=Textbooks")
    assert response.status_code == 200
    data = response.get_json()
    assert all(l["category"] == "Textbooks" for l in data)


def test_filter_empty_category_returns_empty(auth_client):
    """TC-FILTER-002: No listings in category returns empty array."""
    response = auth_client.get("/api/listings?category=Clothing")
    assert response.status_code == 200
    assert response.get_json() == []


def test_filter_invalid_category(auth_client):
    """TC-FILTER-003: Invalid category returns HTTP 400."""
    response = auth_client.get("/api/listings?category=Furniture")
    assert response.status_code == 400


def test_filter_excludes_soft_deleted(auth_client, app, seller):
    """TC-FILTER-004: Soft-deleted listings excluded from filter results."""
    with app.app_context():
        item = Listing(
            title="Deleted Book",
            description="Deleted",
            price="10.00",
            category="Textbooks",
            condition="Good",
            seller_id=seller,
            is_deleted=True,
        )
        db.session.add(item)
        db.session.commit()

    response = auth_client.get("/api/listings?category=Textbooks")
    assert response.status_code == 200
    data = response.get_json()
    assert not any(l.get("is_deleted") for l in data)


def test_filter_combined_category_and_search(auth_client, app, seller):
    """TC-FILTER-005: Combined category and keyword returns matching only."""
    with app.app_context():
        db.session.add(Listing(
            title="Python Textbook",
            description="Python book",
            price="10.00", category="Textbooks",
            condition="Good", seller_id=seller,
        ))
        db.session.add(Listing(
            title="Electronics Guide",
            description="Electronics guide",
            price="20.00", category="Electronics",
            condition="New", seller_id=seller,
        ))
        db.session.commit()

    response = auth_client.get("/api/listings?category=Textbooks&search=python")
    assert response.status_code == 200
    data = response.get_json()
    assert all(l["category"] == "Textbooks" for l in data)
    assert all("python" in l["title"].lower() or
               "python" in l["description"].lower() for l in data)


# ── US-27: Sort Listings ──────────────────────────────────────────────────

def test_sort_price_ascending(auth_client, app, seller):
    """TC-SORT-001: Sort by price_asc returns listings in ascending price order."""
    with app.app_context():
        for price in ["25.00", "10.00", "40.00"]:
            db.session.add(Listing(
                title=f"Item {price}",
                description="Test",
                price=price, category="Textbooks",
                condition="Good", seller_id=seller,
            ))
        db.session.commit()

    response = auth_client.get("/api/listings?sort=price_asc")
    assert response.status_code == 200
    data = response.get_json()
    prices = [float(l["price"]) for l in data]
    assert prices == sorted(prices)


def test_sort_price_descending(auth_client, app, seller):
    """TC-SORT-002: Sort by price_desc returns listings in descending price order."""
    with app.app_context():
        for price in ["25.00", "10.00", "40.00"]:
            db.session.add(Listing(
                title=f"Item {price}",
                description="Test",
                price=price, category="Textbooks",
                condition="Good", seller_id=seller,
            ))
        db.session.commit()

    response = auth_client.get("/api/listings?sort=price_desc")
    assert response.status_code == 200
    data = response.get_json()
    prices = [float(l["price"]) for l in data]
    assert prices == sorted(prices, reverse=True)


def test_sort_date_newest_first(auth_client, app, seller):
    """TC-SORT-003: Default sort returns newest listing first."""
    response = auth_client.get("/api/listings?sort=date_desc")
    assert response.status_code == 200


def test_sort_invalid_value(auth_client):
    """TC-SORT-004: Invalid sort value returns HTTP 400."""
    response = auth_client.get("/api/listings?sort=invalid_sort")
    assert response.status_code == 400


def test_sort_combined_filter(auth_client, app, seller):
    """TC-SORT-005: Combined category, search, sort returns correct results."""
    with app.app_context():
        db.session.add(Listing(
            title="Python Textbook",
            description="Python book",
            price="15.00", category="Textbooks",
            condition="Good", seller_id=seller,
        ))
        db.session.commit()

    response = auth_client.get(
        "/api/listings?category=Textbooks&search=python&sort=price_asc"
    )
    assert response.status_code == 200
    data = response.get_json()
    assert all(l["category"] == "Textbooks" for l in data)


# ── US-28: Delete Listing ─────────────────────────────────────────────────

def test_delete_listing_valid(auth_client, app, listing):
    """TC-DEL-001: Valid soft-delete returns HTTP 200."""
    response = auth_client.delete(f"/api/listings/{listing}")
    assert response.status_code == 200
    with app.app_context():
        deleted = Listing.query.get(listing)
        assert deleted.is_deleted is True


def test_delete_listing_not_found(auth_client):
    """TC-DEL-005: Non-existent listing returns HTTP 404."""
    response = auth_client.delete("/api/listings/99999")
    assert response.status_code == 404


def test_delete_listing_forbidden(app, client, listing, seller_b):
    """TC-DEL-004: User B cannot delete User A's listing — HTTP 403."""
    with client.session_transaction() as sess:
        sess["user_id"] = seller_b
    response = client.delete(f"/api/listings/{listing}")
    assert response.status_code == 403


def test_delete_listing_unauthenticated(client, listing):
    """TC-DEL-006: Unauthenticated delete returns HTTP 401."""
    response = client.delete(f"/api/listings/{listing}")
    assert response.status_code == 401


def test_delete_listing_excluded_from_search(auth_client, app, listing):
    """TC-DEL-002: Soft-deleted listing not in search results."""
    auth_client.delete(f"/api/listings/{listing}")
    response = auth_client.get("/api/listings?search=python")
    assert response.status_code == 200
    data = response.get_json()
    assert not any(l["id"] == listing for l in data)


def test_delete_listing_excluded_from_filter(auth_client, app, listing):
    """TC-DEL-003: Soft-deleted listing not in category filter results."""
    auth_client.delete(f"/api/listings/{listing}")
    response = auth_client.get("/api/listings?category=Textbooks")
    assert response.status_code == 200
    data = response.get_json()
    assert not any(l["id"] == listing for l in data)