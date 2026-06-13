"""API integration tests for US-12: View Pending Offers.

Covers all 8 acceptance criteria:
- AC1: Return all offer details (id, type, price/swap, buyer info)
- AC2: Show buyer contact details (display_name, email, contact_number)
- AC3: Return 404 if listing doesn't exist
- AC4: Empty state message when no offers
- AC5: Filter by status (default: pending)
- AC6: Show swap item details (title, condition, category, owner)
- AC7: Return 403 if user is not listing owner
- AC8: Sort by newest first (created_at DESC)
"""

import pytest
from app.db import get_db
from tests.conftest import seed_user, seed_listing


@pytest.fixture
def auth_client_seller(app, client):
    """Authenticated client as seller (user 2)."""
    with client.session_transaction() as sess:
        sess['user_id'] = 2
    return client


@pytest.fixture
def auth_client_buyer(app, client):
    """Authenticated client as buyer (user 1)."""
    with client.session_transaction() as sess:
        sess['user_id'] = 1
    return client


@pytest.fixture
def seed_data_us12(app):
    """Seed database for US-12 tests."""
    with app.app_context():
        db = get_db()

        # Create users
        seed_user(db, 1, display_name='Buyer One',
                  email='buyer1@mymail.nyp.edu.sg',
                  first_name='Buyer', last_name='One',
                  contact_number='91234567')
        seed_user(db, 2, display_name='Seller',
                  email='seller@mymail.nyp.edu.sg',
                  first_name='Test', last_name='Seller',
                  contact_number='98765432')
        seed_user(db, 3, display_name='Buyer Two',
                  email='buyer2@mymail.nyp.edu.sg',
                  first_name='Buyer', last_name='Two',
                  contact_number='91111111')

        # Create listings
        seed_listing(db, 1, 2, 'Calculus Textbook',
                    'Good condition textbook', 80.0,
                    'Textbooks', 'Good', 'calc.jpg')
        seed_listing(db, 2, 1, 'Scientific Calculator',
                    'TI-84 Plus', 50.0,
                    'Electronics', 'Like New', 'calc2.jpg')
        seed_listing(db, 3, 3, 'Physics Notes',
                    'Complete notes', 20.0,
                    'Notes', 'New', 'notes.jpg')


class TestViewPendingOffersAC1:
    """AC1: Return all offer details (id, type, price/swap, buyer info)."""

    def test_price_offer_returns_all_details(self, auth_client_seller, app, seed_data_us12):
        """AC1: Price offer includes id, type, price, buyer details."""
        with app.app_context():
            db = get_db()
            # Create price offer
            db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status, created_at)
                   VALUES (1, 1, 'price', 75.0, 'pending', '2026-01-01 10:00:00')"""
            )
            db.commit()

        response = auth_client_seller.get('/api/offers/listing/1')

        assert response.status_code == 200
        data = response.get_json()
        assert data['total_offers'] == 1

        offer = data['offers'][0]
        assert 'id' in offer
        assert offer['offer_type'] == 'price'
        assert offer['price_offer'] == 75.0
        assert offer['buyer_id'] == 1
        assert offer['buyer_name'] == 'Buyer One'
        assert offer['status'] == 'pending'

    def test_swap_offer_returns_all_details(self, auth_client_seller, app, seed_data_us12):
        """AC1: Swap offer includes id, type, swap_listing_id, buyer details."""
        with app.app_context():
            db = get_db()
            # Create swap offer
            db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, swap_listing_id, status, created_at)
                   VALUES (1, 1, 'swap', 2, 'pending', '2026-01-01 10:00:00')"""
            )
            db.commit()

        response = auth_client_seller.get('/api/offers/listing/1')

        assert response.status_code == 200
        data = response.get_json()

        offer = data['offers'][0]
        assert offer['offer_type'] == 'swap'
        assert offer['swap_listing_id'] == 2
        assert offer['price_offer'] is None


class TestViewPendingOffersAC2:
    """AC2: Show buyer contact details (display_name, email, contact_number)."""

    def test_buyer_contact_details_included(self, auth_client_seller, app, seed_data_us12):
        """AC2: Response includes buyer display_name, email, contact_number."""
        with app.app_context():
            db = get_db()
            db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 70.0, 'pending')"""
            )
            db.commit()

        response = auth_client_seller.get('/api/offers/listing/1')

        assert response.status_code == 200
        offer = response.get_json()['offers'][0]

        assert offer['buyer_name'] == 'Buyer One'
        assert offer['buyer_email'] == 'buyer1@mymail.nyp.edu.sg'
        assert offer['buyer_contact'] == '91234567'


class TestViewPendingOffersAC3:
    """AC3: Return 404 if listing doesn't exist."""

    def test_nonexistent_listing_returns_404(self, auth_client_seller, seed_data_us12):
        """AC3: Non-existent listing returns 404."""
        response = auth_client_seller.get('/api/offers/listing/999')

        assert response.status_code == 404
        assert 'error' in response.get_json()

    def test_inactive_listing_returns_404(self, auth_client_seller, app, seed_data_us12):
        """AC3: Inactive listing returns 404."""
        with app.app_context():
            db = get_db()
            seed_listing(db, 10, 2, 'Inactive Item', 'Description',
                        50.0, 'Books', 'Good', 'img.jpg', status='inactive')

        response = auth_client_seller.get('/api/offers/listing/10')

        assert response.status_code == 404


class TestViewPendingOffersAC4:
    """AC4: Empty state message when no offers."""

    def test_no_offers_returns_empty_message(self, auth_client_seller, seed_data_us12):
        """AC4: Listing with no offers returns empty state message."""
        response = auth_client_seller.get('/api/offers/listing/1')

        assert response.status_code == 200
        data = response.get_json()

        assert data['total_offers'] == 0
        assert data['message'] == 'No pending offers yet.'
        assert data['offers'] == []

    def test_only_rejected_offers_shows_empty_for_pending(
        self, auth_client_seller, app, seed_data_us12
    ):
        """AC4: Only rejected offers → pending filter shows empty."""
        with app.app_context():
            db = get_db()
            db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 70.0, 'rejected')"""
            )
            db.commit()

        response = auth_client_seller.get('/api/offers/listing/1')

        assert response.status_code == 200
        data = response.get_json()
        assert data['total_offers'] == 0
        assert data['message'] == 'No pending offers yet.'


class TestViewPendingOffersAC5:
    """AC5: Filter by status (default: pending)."""

    def test_default_filter_is_pending(self, auth_client_seller, app, seed_data_us12):
        """AC5: Default filter shows only pending offers."""
        with app.app_context():
            db = get_db()
            # Create offers with different statuses
            db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status, created_at)
                   VALUES
                   (1, 1, 'price', 70.0, 'pending', '2026-01-01 10:00:00'),
                   (1, 3, 'price', 75.0, 'accepted', '2026-01-01 11:00:00'),
                   (1, 1, 'price', 65.0, 'rejected', '2026-01-01 09:00:00')"""
            )
            db.commit()

        response = auth_client_seller.get('/api/offers/listing/1')

        assert response.status_code == 200
        data = response.get_json()

        assert data['status_filter'] == 'pending'
        assert data['total_offers'] == 1
        assert data['offers'][0]['status'] == 'pending'

    def test_filter_by_accepted(self, auth_client_seller, app, seed_data_us12):
        """AC5: Can filter by accepted status."""
        with app.app_context():
            db = get_db()
            db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES
                   (1, 1, 'price', 70.0, 'pending'),
                   (1, 3, 'price', 75.0, 'accepted')"""
            )
            db.commit()

        response = auth_client_seller.get('/api/offers/listing/1?status=accepted')

        assert response.status_code == 200
        data = response.get_json()

        assert data['status_filter'] == 'accepted'
        assert data['total_offers'] == 1
        assert data['offers'][0]['status'] == 'accepted'

    def test_filter_by_rejected(self, auth_client_seller, app, seed_data_us12):
        """AC5: Can filter by rejected status."""
        with app.app_context():
            db = get_db()
            db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 70.0, 'rejected')"""
            )
            db.commit()

        response = auth_client_seller.get('/api/offers/listing/1?status=rejected')

        assert response.status_code == 200
        data = response.get_json()
        assert data['status_filter'] == 'rejected'
        assert data['total_offers'] == 1


class TestViewPendingOffersAC6:
    """AC6: Show swap item details (title, condition, category, owner)."""

    def test_swap_offer_includes_item_details(self, auth_client_seller, app, seed_data_us12):
        """AC6: Swap offer includes swap listing title, condition, category, owner."""
        with app.app_context():
            db = get_db()
            db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, swap_listing_id, status)
                   VALUES (1, 1, 'swap', 2, 'pending')"""
            )
            db.commit()

        response = auth_client_seller.get('/api/offers/listing/1')

        assert response.status_code == 200
        offer = response.get_json()['offers'][0]

        assert offer['swap_listing_title'] == 'Scientific Calculator'
        assert offer['swap_listing_condition'] == 'Like New'
        assert offer['swap_listing_category'] == 'Electronics'
        assert offer['swap_listing_owner'] == 'Buyer One'

    def test_price_offer_has_null_swap_details(self, auth_client_seller, app, seed_data_us12):
        """AC6: Price offers have null swap listing details."""
        with app.app_context():
            db = get_db()
            db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 70.0, 'pending')"""
            )
            db.commit()

        response = auth_client_seller.get('/api/offers/listing/1')

        offer = response.get_json()['offers'][0]
        assert offer['swap_listing_title'] is None
        assert offer['swap_listing_condition'] is None
        assert offer['swap_listing_category'] is None


class TestViewPendingOffersAC7:
    """AC7: Return 403 if user is not listing owner."""

    def test_non_owner_returns_403(self, auth_client_buyer, seed_data_us12):
        """AC7: User who doesn't own listing gets 403."""
        response = auth_client_buyer.get('/api/offers/listing/1')

        assert response.status_code == 403
        data = response.get_json()
        assert 'error' in data
        assert 'owner' in data['error'].lower()

    def test_unauthenticated_returns_401(self, client, seed_data_us12):
        """AC7: Unauthenticated request returns 401."""
        response = client.get('/api/offers/listing/1')

        assert response.status_code == 401


class TestViewPendingOffersAC8:
    """AC8: Sort by newest first (created_at DESC)."""

    def test_offers_sorted_by_newest_first(self, auth_client_seller, app, seed_data_us12):
        """AC8: Offers sorted by created_at DESC (newest first)."""
        with app.app_context():
            db = get_db()
            # Create offers with different timestamps
            db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status, created_at)
                   VALUES
                   (1, 1, 'price', 60.0, 'pending', '2026-01-01 09:00:00'),
                   (1, 3, 'price', 70.0, 'pending', '2026-01-01 11:00:00'),
                   (1, 1, 'price', 65.0, 'pending', '2026-01-01 10:00:00')"""
            )
            db.commit()

        response = auth_client_seller.get('/api/offers/listing/1')

        assert response.status_code == 200
        offers = response.get_json()['offers']

        assert len(offers) == 3
        # Check sorted by newest first
        assert offers[0]['price_offer'] == 70.0  # 11:00
        assert offers[1]['price_offer'] == 65.0  # 10:00
        assert offers[2]['price_offer'] == 60.0  # 09:00

    def test_multiple_offers_maintain_order(self, auth_client_seller, app, seed_data_us12):
        """AC8: Multiple offers maintain DESC order."""
        with app.app_context():
            db = get_db()
            # Create 5 offers
            for i in range(5):
                db.execute(
                    """INSERT INTO offers
                       (listing_id, buyer_id, offer_type, price_offer, status, created_at)
                       VALUES (1, 1, 'price', ?, 'pending', ?)""",
                    (50.0 + i, f'2026-01-01 10:{i:02d}:00')
                )
            db.commit()

        response = auth_client_seller.get('/api/offers/listing/1')
        offers = response.get_json()['offers']

        # Verify DESC order
        prices = [offer['price_offer'] for offer in offers]
        assert prices == [54.0, 53.0, 52.0, 51.0, 50.0]
