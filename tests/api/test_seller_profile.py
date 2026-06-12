"""API / page tests — GET /users/<seller_id>/profile — US-10."""
import pytest
from tests.conftest import seed_user, seed_transaction, seed_review


def test_us10_ac5_unauthenticated_redirects(client):
    """AC5: unauthenticated → redirect to /login (3xx)."""
    resp = client.get('/users/1/profile')
    assert resp.status_code in (301, 302, 303, 307, 308)
    assert 'login' in resp.headers.get('Location', '').lower()


def test_us10_ac1_page_200(auth_client, app):
    """AC1: page loads with 200 for authenticated user."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'SellerName')

    resp = auth_client.get('/users/2/profile')
    assert resp.status_code == 200
    assert b'SellerName' in resp.data


def test_us10_ac2_average_displayed_as_one_dp(auth_client, app):
    """AC2: ratings 4,3,5 → page shows exactly '4.0'."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_transaction(db, 1, buyer_id=1, seller_id=2)
        seed_review(db, 1, reviewer_id=1, reviewee_id=2, rating=4)
        seed_transaction(db, 2, buyer_id=1, seller_id=2)
        seed_review(db, 2, reviewer_id=1, reviewee_id=2, rating=3)
        seed_transaction(db, 3, buyer_id=1, seller_id=2)
        seed_review(db, 3, reviewer_id=1, reviewee_id=2, rating=5)

    resp = auth_client.get('/users/2/profile')
    assert resp.status_code == 200
    assert b'4.0' in resp.data


def test_us10_ac3_no_reviews_shows_na(auth_client, app):
    """AC3: seller with no reviews → 'No reviews yet.' and 'N/A'."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')

    resp = auth_client.get('/users/2/profile')
    assert resp.status_code == 200
    assert b'No reviews yet.' in resp.data
    assert b'N/A' in resp.data


def test_us10_nonexistent_seller_returns_404(auth_client):
    """Negative: seller does not exist → 404."""
    resp = auth_client.get('/users/9999/profile')
    assert resp.status_code == 404
