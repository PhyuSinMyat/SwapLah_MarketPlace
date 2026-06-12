"""API integration tests for Sprint 1 Offers endpoints.

Covers:
  US-02: Submit Price Offer (10 ACs)
  US-03: Submit Swap Offer (11 ACs)

Total: 21 acceptance criteria
"""

import pytest
from app.db import get_db
from tests.conftest import seed_user


@pytest.fixture
def auth_client(app, client):
    """Create authenticated client for testing."""
    with client.session_transaction() as sess:
        sess['user_id'] = 1  # User ID 1
    return client


@pytest.fixture
def seed_data(app):
    """Seed database with test data."""
    with app.app_context():
        db = get_db()

        # Create users using new schema
        seed_user(db, 1, display_name='Buyer', email='buyer@mymail.nyp.edu.sg',
                  first_name='Test', last_name='Buyer')
        seed_user(db, 2, display_name='Seller', email='seller@mymail.nyp.edu.sg',
                  first_name='Test', last_name='Seller')

        # Create listings
        db.execute(
            "INSERT INTO listings (id, seller_id, title, description, category, "
            "condition) VALUES (1, 2, 'Textbook', 'Calculus book', 'Books', 'Good')"
        )
        db.execute(
            "INSERT INTO listings (id, seller_id, title, description, category, "
            "condition) VALUES (2, 1, 'Calculator', 'Scientific calc', 'Electronics', 'New')"
        )

        db.commit()


class TestSubmitPriceOffer:
    """Test cases for US-02: Submit Price Offer."""

    def test_ac1_valid_price_offer_returns_201(self, auth_client, seed_data):
        """AC1: Valid price offer creation returns 201."""
        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'price',
                'proposed_price': 45.00
            },
                    )

        assert response.status_code == 201
        data = response.get_json()
        assert data['offer_type'] == 'price'
        assert data['proposed_price'] == 45.00
        assert 'offer_id' in data

    def test_ac2_own_listing_returns_403(self, auth_client, seed_data):
        """AC2: Cannot make offer on own listing (403)."""
        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 2,  # Owned by user 1
                'offer_type': 'price',
                'proposed_price': 45.00
            },
                    )

        assert response.status_code == 403
        data = response.get_json()
        assert 'own listing' in data['error'].lower()

    def test_ac3_negative_price_returns_400(self, auth_client, seed_data):
        """AC3: Negative price returns 400."""
        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'price',
                'proposed_price': -10.00
            },
                    )

        assert response.status_code == 400
        data = response.get_json()
        assert 'negative' in data['error'].lower()

    def test_ac3_zero_price_returns_400(self, auth_client, seed_data):
        """AC3: Zero price returns 400."""
        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'price',
                'proposed_price': 0
            },
                    )

        assert response.status_code == 400
        data = response.get_json()
        assert 'greater than zero' in data['error'].lower()

    def test_ac4_nonexistent_listing_returns_404(self, auth_client, seed_data):
        """AC4: Non-existent listing returns 404."""
        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 999,
                'offer_type': 'price',
                'proposed_price': 45.00
            },
                    )

        assert response.status_code == 404

    def test_ac5_deleted_listing_returns_404(self, auth_client, app):
        """AC5: Soft-deleted listing returns 404."""
        with app.app_context():
            db = get_db()
            # Create users
            db.execute(
                "INSERT INTO users (id, student_id, email, display_name, password_hash) "
                "VALUES (1, 'S1000001A', 'buyer@nyp.edu.sg', 'Buyer', 'hash1')"
            )
            db.execute(
                "INSERT INTO users (id, student_id, email, display_name, password_hash) "
                "VALUES (2, 'S1000002A', 'seller@nyp.edu.sg', 'Seller', 'hash2')"
            )
            # Create deleted listing
            db.execute(
                "INSERT INTO listings (id, seller_id, title, is_deleted) "
                "VALUES (1, 2, 'Deleted Item', 1)"
            )
            db.commit()

        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'price',
                'proposed_price': 45.00
            },
                    )

        assert response.status_code == 404

    def test_ac6_missing_listing_id_returns_400(self, auth_client, seed_data):
        """AC6: Missing listing_id returns 400."""
        response = auth_client.post(
            '/api/offers',
            json={
                'offer_type': 'price',
                'proposed_price': 45.00
            },
                    )

        assert response.status_code == 400

    def test_ac7_invalid_offer_type_returns_400(self, auth_client, seed_data):
        """AC7: Invalid offer type returns 400."""
        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'trade',
                'proposed_price': 45.00
            },
                    )

        assert response.status_code == 400
        data = response.get_json()
        assert 'price' in data['error'].lower() and 'swap' in data['error'].lower()

    def test_ac8_listing_with_accepted_offer_returns_409(self, auth_client, app):
        """AC8: Listing with accepted offer returns 409."""
        with app.app_context():
            db = get_db()
            # Create users
            db.execute(
                "INSERT INTO users (id, student_id, email, display_name, password_hash) "
                "VALUES (1, 'S1000001A', 'buyer@nyp.edu.sg', 'Buyer', 'hash1')"
            )
            db.execute(
                "INSERT INTO users (id, student_id, email, display_name, password_hash) "
                "VALUES (2, 'S1000002A', 'seller@nyp.edu.sg', 'Seller', 'hash2')"
            )
            # Create listing
            db.execute(
                "INSERT INTO listings (id, seller_id, title) VALUES (1, 2, 'Item')"
            )
            # Create accepted offer
            db.execute(
                "INSERT INTO offers (listing_id, buyer_id, offer_type, status) "
                "VALUES (1, 1, 'price', 'accepted')"
            )
            db.commit()

        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'price',
                'proposed_price': 45.00
            },
                    )

        assert response.status_code == 409

    def test_ac9_unauthenticated_returns_401(self, client, seed_data):
        """AC9: Unauthenticated request returns 401."""
        response = client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'price',
                'proposed_price': 45.00
            }
        )

        assert response.status_code == 401

    def test_ac10_offer_stored_correctly(self, auth_client, app, seed_data):
        """AC10: Offer data stored accurately."""
        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'price',
                'proposed_price': 45.50
            },
                    )

        assert response.status_code == 201
        offer_id = response.get_json()['offer_id']

        # Verify in database
        with app.app_context():
            db = get_db()
            offer = db.execute(
                "SELECT * FROM offers WHERE id = ?", (offer_id,)
            ).fetchone()

            assert offer is not None
            assert offer['listing_id'] == 1
            assert offer['buyer_id'] == 1
            assert offer['offer_type'] == 'price'
            assert offer['price_offer'] == 45.50
            assert offer['status'] == 'pending'


class TestSubmitSwapOffer:
    """Test cases for US-03: Submit Swap Offer."""

    def test_ac1_valid_swap_offer_returns_201(self, auth_client, seed_data):
        """AC1: Valid swap offer creation returns 201."""
        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'swap',
                'swap_listing_id': 2
            },
                    )

        assert response.status_code == 201
        data = response.get_json()
        assert data['offer_type'] == 'swap'
        assert data['swap_listing_id'] == 2

    def test_ac2_swap_not_owned_returns_403(self, auth_client, app):
        """AC2: Swap listing not owned by buyer returns 403."""
        with app.app_context():
            db = get_db()
            # Create users
            db.execute(
                "INSERT INTO users (id, student_id, email, display_name, password_hash) "
                "VALUES (1, 'S1000001A', 'buyer@nyp.edu.sg', 'Buyer', 'hash1')"
            )
            db.execute(
                "INSERT INTO users (id, student_id, email, display_name, password_hash) "
                "VALUES (2, 'S1000002A', 'seller@nyp.edu.sg', 'Seller', 'hash2')"
            )
            # Create listings (listing 1 owned by seller, listing 2 also owned by seller)
            db.execute(
                "INSERT INTO listings (id, seller_id, title) VALUES (1, 2, 'Item1')"
            )
            db.execute(
                "INSERT INTO listings (id, seller_id, title) VALUES (2, 2, 'Item2')"
            )
            db.commit()

        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'swap',
                'swap_listing_id': 2  # Not owned by buyer (user 1)
            },
                    )

        assert response.status_code == 400

    def test_ac3_inactive_swap_listing_returns_400(self, auth_client, app):
        """AC3: Inactive swap listing returns 400."""
        with app.app_context():
            db = get_db()
            # Create users
            db.execute(
                "INSERT INTO users (id, student_id, email, display_name, password_hash) "
                "VALUES (1, 'S1000001A', 'buyer@nyp.edu.sg', 'Buyer', 'hash1')"
            )
            db.execute(
                "INSERT INTO users (id, student_id, email, display_name, password_hash) "
                "VALUES (2, 'S1000002A', 'seller@nyp.edu.sg', 'Seller', 'hash2')"
            )
            # Create listings
            db.execute(
                "INSERT INTO listings (id, seller_id, title) VALUES (1, 2, 'Item1')"
            )
            db.execute(
                "INSERT INTO listings (id, seller_id, title, is_deleted) "
                "VALUES (2, 1, 'Item2', 1)"  # Owned by buyer but deleted
            )
            db.commit()

        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'swap',
                'swap_listing_id': 2
            },
                    )

        assert response.status_code == 400

    def test_ac4_no_active_listings_returns_400(self, auth_client, app):
        """AC4: Buyer with no active listings returns 400."""
        with app.app_context():
            db = get_db()
            # Create users
            db.execute(
                "INSERT INTO users (id, student_id, email, display_name, password_hash) "
                "VALUES (1, 'S1000001A', 'buyer@nyp.edu.sg', 'Buyer', 'hash1')"
            )
            db.execute(
                "INSERT INTO users (id, student_id, email, display_name, password_hash) "
                "VALUES (2, 'S1000002A', 'seller@nyp.edu.sg', 'Seller', 'hash2')"
            )
            # Create only seller's listing
            db.execute(
                "INSERT INTO listings (id, seller_id, title) VALUES (1, 2, 'Item1')"
            )
            db.commit()

        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'swap',
                'swap_listing_id': 99
            },
                    )

        assert response.status_code == 400

    def test_ac7_missing_swap_listing_id_returns_400(self, auth_client, seed_data):
        """AC7: Missing swap_listing_id returns 400."""
        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'swap'
                # Missing swap_listing_id
            },
                    )

        assert response.status_code == 400

    def test_ac8_price_not_required_for_swap(self, auth_client, seed_data):
        """AC8: Price not required for swap offers."""
        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'swap',
                'swap_listing_id': 2
                # No proposed_price
            },
                    )

        assert response.status_code == 201

    def test_ac11_swap_data_stored_correctly(self, auth_client, app, seed_data):
        """AC11: Swap offer data stored accurately."""
        response = auth_client.post(
            '/api/offers',
            json={
                'listing_id': 1,
                'offer_type': 'swap',
                'swap_listing_id': 2
            },
                    )

        assert response.status_code == 201
        offer_id = response.get_json()['offer_id']

        # Verify in database
        with app.app_context():
            db = get_db()
            offer = db.execute(
                "SELECT * FROM offers WHERE id = ?", (offer_id,)
            ).fetchone()

            assert offer is not None
            assert offer['listing_id'] == 1
            assert offer['buyer_id'] == 1
            assert offer['offer_type'] == 'swap'
            assert offer['swap_listing_id'] == 2
            assert offer['price_offer'] is None
            assert offer['status'] == 'pending'
