from app import db
from app.models import Listing, Offer, User
from app.utils.validators import validate_listing, validate_registration


def _add_listing(seller_id="seller-id", title="Calculator"):
    seller = User(
        id=seller_id,
        student_id=f"{seller_id}-student",
        first_name="Listing",
        last_name="Seller",
        display_name="Listing Seller",
        email=f"{seller_id}@nyp.edu.sg",
        contact_number="12345678",
        password_hash="unused",
    )
    listing = Listing(
        title=title,
        description="Scientific calculator",
        price="10",
        category="Electronics",
        condition="Good",
        seller_id=seller_id,
    )
    db.session.add_all([seller, listing])
    db.session.commit()
    return listing


def test_validators_report_expected_errors():
    registration_errors = validate_registration({
        "email": "student@example.com",
        "password": "short",
    })
    assert "student_id is required" in registration_errors
    assert "Only NYP email addresses are accepted" in registration_errors
    assert "Password must be at least 8 characters" in registration_errors

    listing_errors = validate_listing({
        "title": "Book",
        "description": "Notes",
        "price": "Free",
        "category": "Invalid",
        "condition": "Old",
    })
    assert any("Invalid category" in e for e in listing_errors)
    assert any("Invalid condition" in e for e in listing_errors)


def test_listing_api_crud(client):
    create_response = client.post("/api/listings", json={
        "title": "Python Textbook",
        "description": "Year 1 IT notes",
        "price": "Free",
        "category": "Books",
        "condition": "Like New",
    })
    assert create_response.status_code == 201
    listing_id = create_response.json["id"]

    list_response = client.get("/api/listings?search=Python&category=Books")
    assert list_response.status_code == 200
    assert len(list_response.json) == 1

    detail_response = client.get(f"/api/listings/{listing_id}")
    assert detail_response.status_code == 200
    assert detail_response.json["seller_display_name"] == "Test User"

    update_response = client.put(f"/api/listings/{listing_id}", json={
        "title": "Updated Python Textbook",
        "description": "Updated notes",
        "price": "5",
        "category": "Books",
        "condition": "Good",
    })
    assert update_response.status_code == 200
    assert update_response.json["title"] == "Updated Python Textbook"

    delete_response = client.delete(f"/api/listings/{listing_id}")
    assert delete_response.status_code == 200

    missing_response = client.get(f"/api/listings/{listing_id}")
    assert missing_response.status_code == 404


def test_listing_api_rejects_bad_or_forbidden_requests(client):
    listing = _add_listing()

    bad_response = client.post("/api/listings", json={
        "title": "",
        "description": "Missing fields",
        "price": "Free",
        "category": "Wrong",
        "condition": "Good",
    })
    assert bad_response.status_code == 400

    forbidden_response = client.put(f"/api/listings/{listing.id}", json={
        "title": "Nope",
        "description": "Not owner",
        "price": "1",
        "category": "Electronics",
        "condition": "Good",
    })
    assert forbidden_response.status_code == 403

    with client.session_transaction() as session:
        session.clear()
    unauthorized_response = client.post("/api/listings", json={})
    assert unauthorized_response.status_code == 401


def test_offers_api_create_list_and_update(client):
    listing = _add_listing()

    create_response = client.post("/api/offers", json={
        "listing_id": listing.id,
        "offer_type": "cash",
        "proposed_price": "8",
    })
    assert create_response.status_code == 201
    offer_id = create_response.json["id"]

    list_response = client.get("/api/offers")
    assert list_response.status_code == 200
    assert list_response.json[0]["id"] == offer_id

    cancel_response = client.put(f"/api/offers/{offer_id}", json={
        "status": "cancelled",
    })
    assert cancel_response.status_code == 200
    assert cancel_response.json["status"] == "cancelled"

    bad_status_response = client.put(f"/api/offers/{offer_id}", json={
        "status": "unknown",
    })
    assert bad_status_response.status_code == 400


def test_offers_api_seller_can_accept(client):
    listing = _add_listing()
    offer = Offer(
        listing_id=listing.id,
        buyer_id="test-user-id",
        offer_type="cash",
        proposed_price="9",
    )
    db.session.add(offer)
    db.session.commit()

    with client.session_transaction() as session:
        session["user_id"] = "seller-id"

    response = client.put(f"/api/offers/{offer.id}", json={"status": "accepted"})
    assert response.status_code == 200
    assert response.json["status"] == "accepted"


def test_admin_and_reviews_api(client):
    listing = _add_listing()

    users_response = client.get("/admin/users")
    assert users_response.status_code == 200
    assert any(user["id"] == "test-user-id" for user in users_response.json)

    toggle_response = client.put("/admin/users/test-user-id/toggle")
    assert toggle_response.status_code == 200
    assert toggle_response.json["active"] is False

    delete_response = client.delete(f"/admin/listings/{listing.id}/delete")
    assert delete_response.status_code == 200

    incomplete_review = client.post("/api/reviews", json={
        "transaction_complete": False,
    })
    assert incomplete_review.status_code == 400

    complete_review = client.post("/api/reviews", json={
        "transaction_complete": True,
        "rating": 5,
        "comment": "Great seller!",
    })
    assert complete_review.status_code == 201

    reviews_response = client.get("/api/reviews/test-user-id")
    assert reviews_response.status_code == 200
