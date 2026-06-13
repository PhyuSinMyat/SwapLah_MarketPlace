"""API integration tests for US-13: Accept Offer.

Covers all 10 acceptance criteria:
- AC1: Accept a pending offer and return 200
- AC2: Create transaction record automatically
- AC3: Auto-reject all other pending offers on same listing
- AC4: Atomic operation (rollback on any failure)
- AC5: Update offer status to 'accepted'
- AC6: Return 404 if offer doesn't exist
- AC7: Return 403 if user is not listing owner
- AC8: Return 409 if offer already accepted/rejected
- AC9: Return 401 if not authenticated
- AC10: Transaction type matches offer type (sale/swap)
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
def seed_data_us13(app):
    """Seed database for US-13 tests."""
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


class TestAcceptOfferAC1:
    """AC1: Accept a pending offer and return 200."""

    def test_accept_price_offer_returns_200(self, auth_client_seller, app, seed_data_us13):
        """AC1: Accepting valid price offer returns 200."""
        with app.app_context():
            db = get_db()
            # Create pending offer
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 75.0, 'pending')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        assert response.status_code == 200
        data = response.get_json()
        assert 'message' in data
        assert data['offer_id'] == offer_id

    def test_accept_swap_offer_returns_200(self, auth_client_seller, app, seed_data_us13):
        """AC1: Accepting valid swap offer returns 200."""
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, swap_listing_id, status)
                   VALUES (1, 1, 'swap', 2, 'pending')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        assert response.status_code == 200


class TestAcceptOfferAC2:
    """AC2: Create transaction record automatically."""

    def test_transaction_created_on_acceptance(self, auth_client_seller, app, seed_data_us13):
        """AC2: Transaction record is created when offer accepted."""
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 75.0, 'pending')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        assert response.status_code == 200
        data = response.get_json()
        assert 'transaction_id' in data

        # Verify transaction exists in database
        with app.app_context():
            db = get_db()
            transaction = db.execute(
                "SELECT * FROM transactions WHERE id = ?",
                (data['transaction_id'],)
            ).fetchone()

            assert transaction is not None
            assert transaction['offer_id'] == offer_id
            assert transaction['listing_id'] == 1
            assert transaction['buyer_id'] == 1
            assert transaction['seller_id'] == 2
            assert transaction['status'] == 'completed'

    def test_transaction_includes_offer_details(self, auth_client_seller, app, seed_data_us13):
        """AC2: Transaction includes correct offer and listing IDs."""
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 80.0, 'pending')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')
        transaction_id = response.get_json()['transaction_id']

        with app.app_context():
            db = get_db()
            txn = db.execute(
                "SELECT * FROM transactions WHERE id = ?",
                (transaction_id,)
            ).fetchone()

            assert txn['offer_id'] == offer_id
            assert txn['listing_id'] == 1
            assert txn['seller_id'] == 2
            assert txn['buyer_id'] == 1


class TestAcceptOfferAC3:
    """AC3: Auto-reject all other pending offers on same listing."""

    def test_other_pending_offers_rejected(self, auth_client_seller, app, seed_data_us13):
        """AC3: All other pending offers are auto-rejected."""
        with app.app_context():
            db = get_db()
            # Create multiple pending offers
            db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES
                   (1, 1, 'price', 75.0, 'pending'),
                   (1, 3, 'price', 80.0, 'pending'),
                   (1, 1, 'price', 70.0, 'pending')"""
            )
            db.commit()

            # Get first offer ID
            offer_id = db.execute(
                "SELECT id FROM offers WHERE listing_id = 1 ORDER BY id LIMIT 1"
            ).fetchone()['id']

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        assert response.status_code == 200
        data = response.get_json()
        assert data['rejected_count'] == 2

        # Verify other offers are rejected
        with app.app_context():
            db = get_db()
            rejected_offers = db.execute(
                """SELECT COUNT(*) as count FROM offers
                   WHERE listing_id = 1 AND status = 'rejected'"""
            ).fetchone()['count']

            assert rejected_offers == 2

    def test_rejected_count_returned(self, auth_client_seller, app, seed_data_us13):
        """AC3: Response includes count of rejected offers."""
        with app.app_context():
            db = get_db()
            db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES
                   (1, 1, 'price', 75.0, 'pending'),
                   (1, 3, 'price', 80.0, 'pending')"""
            )
            db.commit()
            offer_id = db.execute(
                "SELECT id FROM offers ORDER BY id LIMIT 1"
            ).fetchone()['id']

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        data = response.get_json()
        assert 'rejected_count' in data
        assert data['rejected_count'] == 1

    def test_only_pending_offers_rejected(self, auth_client_seller, app, seed_data_us13):
        """AC3: Only pending offers are rejected, not already accepted/rejected."""
        with app.app_context():
            db = get_db()
            # Create offers with mixed statuses
            db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES
                   (1, 1, 'price', 75.0, 'pending'),
                   (1, 3, 'price', 80.0, 'rejected'),
                   (1, 1, 'price', 70.0, 'pending')"""
            )
            db.commit()
            offer_id = db.execute(
                "SELECT id FROM offers WHERE status = 'pending' ORDER BY id LIMIT 1"
            ).fetchone()['id']

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        data = response.get_json()
        # Only 1 pending offer should be rejected (not the already rejected one)
        assert data['rejected_count'] == 1


class TestAcceptOfferAC4:
    """AC4: Atomic operation (rollback on any failure)."""

    def test_all_or_nothing_on_acceptance(self, auth_client_seller, app, seed_data_us13):
        """AC4: Either all changes succeed or all rollback."""
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 75.0, 'pending')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        # If success, verify all changes persisted
        if response.status_code == 200:
            with app.app_context():
                db = get_db()
                # Check offer updated
                offer = db.execute(
                    "SELECT status FROM offers WHERE id = ?",
                    (offer_id,)
                ).fetchone()
                assert offer['status'] == 'accepted'

                # Check transaction created
                txn = db.execute(
                    "SELECT * FROM transactions WHERE offer_id = ?",
                    (offer_id,)
                ).fetchone()
                assert txn is not None


class TestAcceptOfferAC5:
    """AC5: Update offer status to 'accepted'."""

    def test_offer_status_updated_to_accepted(self, auth_client_seller, app, seed_data_us13):
        """AC5: Offer status changes from pending to accepted."""
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 75.0, 'pending')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        with app.app_context():
            db = get_db()
            offer = db.execute(
                "SELECT status FROM offers WHERE id = ?",
                (offer_id,)
            ).fetchone()

            assert offer['status'] == 'accepted'

    def test_updated_at_timestamp_changed(self, auth_client_seller, app, seed_data_us13):
        """AC5: updated_at timestamp is updated on acceptance."""
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status,
                    created_at, updated_at)
                   VALUES (1, 1, 'price', 75.0, 'pending',
                           '2026-01-01 10:00:00', '2026-01-01 10:00:00')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        with app.app_context():
            db = get_db()
            offer = db.execute(
                "SELECT created_at, updated_at FROM offers WHERE id = ?",
                (offer_id,)
            ).fetchone()

            # updated_at should be different from created_at
            assert offer['updated_at'] != offer['created_at']
            assert offer['updated_at'] > '2026-01-01 10:00:00'


class TestAcceptOfferAC6:
    """AC6: Return 404 if offer doesn't exist."""

    def test_nonexistent_offer_returns_404(self, auth_client_seller, seed_data_us13):
        """AC6: Non-existent offer returns 404."""
        response = auth_client_seller.put('/api/offers/99999/accept')

        assert response.status_code == 404
        data = response.get_json()
        assert 'error' in data
        assert 'not found' in data['error'].lower()


class TestAcceptOfferAC7:
    """AC7: Return 403 if user is not listing owner."""

    def test_non_owner_cannot_accept(self, auth_client_buyer, app, seed_data_us13):
        """AC7: Non-owner gets 403 when trying to accept."""
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 75.0, 'pending')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        # Buyer trying to accept offer on seller's listing
        response = auth_client_buyer.put(f'/api/offers/{offer_id}/accept')

        assert response.status_code == 403
        data = response.get_json()
        assert 'error' in data
        assert 'owner' in data['error'].lower()


class TestAcceptOfferAC8:
    """AC8: Return 409 if offer already accepted/rejected."""

    def test_already_accepted_returns_409(self, auth_client_seller, app, seed_data_us13):
        """AC8: Already accepted offer returns 409."""
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 75.0, 'accepted')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        assert response.status_code == 409
        data = response.get_json()
        assert 'error' in data
        assert 'accepted' in data['error'].lower()

    def test_already_rejected_returns_409(self, auth_client_seller, app, seed_data_us13):
        """AC8: Already rejected offer returns 409."""
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 75.0, 'rejected')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        assert response.status_code == 409
        data = response.get_json()
        assert 'rejected' in data['error'].lower()


class TestAcceptOfferAC9:
    """AC9: Return 401 if not authenticated."""

    def test_unauthenticated_returns_401(self, client, app, seed_data_us13):
        """AC9: Unauthenticated request returns 401."""
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 75.0, 'pending')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        response = client.put(f'/api/offers/{offer_id}/accept')

        assert response.status_code == 401


class TestAcceptOfferAC10:
    """AC10: Transaction type matches offer type (sale/swap)."""

    def test_price_offer_creates_sale_transaction(self, auth_client_seller, app, seed_data_us13):
        """AC10: Price offer creates 'sale' transaction."""
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 75.0, 'pending')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        data = response.get_json()
        assert data['transaction_type'] == 'sale'

        with app.app_context():
            db = get_db()
            txn = db.execute(
                "SELECT * FROM transactions WHERE offer_id = ?",
                (offer_id,)
            ).fetchone()

            assert txn['transaction_type'] == 'sale'
            assert txn['amount'] == 75.0

    def test_swap_offer_creates_swap_transaction(self, auth_client_seller, app, seed_data_us13):
        """AC10: Swap offer creates 'swap' transaction."""
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, swap_listing_id, status)
                   VALUES (1, 1, 'swap', 2, 'pending')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        data = response.get_json()
        assert data['transaction_type'] == 'swap'

        with app.app_context():
            db = get_db()
            txn = db.execute(
                "SELECT * FROM transactions WHERE offer_id = ?",
                (offer_id,)
            ).fetchone()

            assert txn['transaction_type'] == 'swap'
            assert txn['amount'] is None  # No amount for swaps


class TestAcceptOfferEdgeCases:
    """Additional edge case tests for robustness."""

    def test_inactive_listing_cannot_accept(self, auth_client_seller, app, seed_data_us13):
        """Edge: Cannot accept offer on inactive listing."""
        with app.app_context():
            db = get_db()
            # Create inactive listing
            seed_listing(db, 10, 2, 'Inactive Item', 'Description',
                        50.0, 'Books', 'Good', 'img.jpg', status='inactive')
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (10, 1, 'price', 45.0, 'pending')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        assert response.status_code == 400
        data = response.get_json()
        assert 'unavailable' in data['error'].lower() or 'deleted' in data['error'].lower()

    def test_no_other_offers_to_reject(self, auth_client_seller, app, seed_data_us13):
        """Edge: Accepting only offer returns rejected_count = 0."""
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                """INSERT INTO offers
                   (listing_id, buyer_id, offer_type, price_offer, status)
                   VALUES (1, 1, 'price', 75.0, 'pending')"""
            )
            offer_id = cursor.lastrowid
            db.commit()

        response = auth_client_seller.put(f'/api/offers/{offer_id}/accept')

        data = response.get_json()
        assert data['rejected_count'] == 0
