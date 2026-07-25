"""Unit tests for the @offers_bp.route view functions themselves, using
Flask's own test_request_context() — a first-party technique for
unit-testing view functions directly, without going through the WSGI/
routing layer that app.test_client() exercises.

This is NOT mocking: test_request_context() pushes a real Flask request
and app context, and `session` is a real (in-memory) session object — the
view functions run exactly as they would in production, just invoked
directly rather than via an HTTP request. See Flask's own docs on unit
testing for this exact pattern.

Data is seeded directly via SQL in a separate `app.app_context()` block
first (the shared-cache in-memory DB — see tests/conftest.py's docstring
— means a later, separate context still sees the same data).
"""

from flask import session

from app.db import get_db
from app.offers.routes import (
    submit_offer,
    get_listing_offers,
    accept_offer,
    reject_offer,
    get_my_offers,
    get_transaction_detail,
    get_transaction_history,
    my_offers_page,
    transaction_history_page,
    transaction_detail_page,
)
from tests.conftest import seed_user, seed_listing


def _insert_offer(db, listing_id=1, buyer_id=1, offer_type='price',
                   price_offer=75.0, swap_listing_id=None, status='pending'):
    cursor = db.execute(
        """INSERT INTO offers
           (listing_id, buyer_id, offer_type, price_offer, swap_listing_id, status)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (listing_id, buyer_id, offer_type, price_offer, swap_listing_id, status)
    )
    db.commit()
    return cursor.lastrowid


def _insert_transaction(db, offer_id, listing_id, seller_id, buyer_id,
                         transaction_type='sale', amount=75.0, swap_listing_id=None):
    cursor = db.execute(
        """INSERT INTO transactions
           (offer_id, listing_id, seller_id, buyer_id,
            transaction_type, amount, swap_listing_id, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, 'completed')""",
        (offer_id, listing_id, seller_id, buyer_id, transaction_type, amount, swap_listing_id)
    )
    db.commit()
    return cursor.lastrowid


def _seed_basic(db):
    """Seller (2) owns listing 1; buyer (1) owns listing 2 (for swaps)."""
    seed_user(db, 1, display_name='Buyer One',
              email='buyer1@mymail.nyp.edu.sg', contact_number='91234567')
    seed_user(db, 2, display_name='Seller One',
              email='seller1@mymail.nyp.edu.sg', contact_number='98765432')
    seed_listing(db, 1, 2, 'Calculus Textbook', 'Good condition', 80.0,
                 'Textbooks', 'Good', 'calc.jpg')
    seed_listing(db, 2, 1, 'Scientific Calculator', 'TI-84', 50.0,
                 'Electronics', 'Like New', 'calc2.jpg')


# ---------------------------------------------------------------------------
# submit_offer — US-02/US-03
# ---------------------------------------------------------------------------

class TestSubmitOffer:
    def test_valid_price_offer_returns_201(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/offers', method='POST', json={
            'listing_id': 1, 'offer_type': 'price', 'proposed_price': 75.0
        }):
            session['user_id'] = 1
            response, status = submit_offer()
            assert status == 201
            assert response.get_json()['offer_type'] == 'price'

    def test_valid_swap_offer_returns_201(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/offers', method='POST', json={
            'listing_id': 1, 'offer_type': 'swap', 'swap_listing_id': 2
        }):
            session['user_id'] = 1
            response, status = submit_offer()
            assert status == 201
            assert response.get_json()['offer_type'] == 'swap'

    def test_unauthenticated_returns_401(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/offers', method='POST', json={
            'listing_id': 1, 'offer_type': 'price', 'proposed_price': 75.0
        }):
            response, status = submit_offer()
            assert status == 401

    def test_missing_listing_id_returns_400(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/offers', method='POST', json={
            'offer_type': 'price', 'proposed_price': 75.0
        }):
            session['user_id'] = 1
            response, status = submit_offer()
            assert status == 400

    def test_invalid_offer_type_returns_400(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/offers', method='POST', json={
            'listing_id': 1, 'offer_type': 'rental'
        }):
            session['user_id'] = 1
            response, status = submit_offer()
            assert status == 400

    def test_own_listing_returns_403(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/offers', method='POST', json={
            'listing_id': 1, 'offer_type': 'price', 'proposed_price': 75.0
        }):
            session['user_id'] = 2  # seller of listing 1
            response, status = submit_offer()
            assert status == 403

    def test_swap_offer_with_no_active_listings_returns_400(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            seed_user(db, 3, display_name='No Listings User',
                      email='nolistings@mymail.nyp.edu.sg', contact_number='91114444')

        with app.test_request_context('/api/offers', method='POST', json={
            'listing_id': 1, 'offer_type': 'swap', 'swap_listing_id': 999
        }):
            session['user_id'] = 3  # owns no listings at all
            response, status = submit_offer()
            assert status == 400


# ---------------------------------------------------------------------------
# get_listing_offers — US-12
# ---------------------------------------------------------------------------

class TestGetListingOffers:
    def test_owner_sees_offers(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            _insert_offer(db, listing_id=1, buyer_id=1)

        with app.test_request_context('/api/offers/listing/1'):
            session['user_id'] = 2
            response, status = get_listing_offers(1)
            assert status == 200
            assert response.get_json()['total_offers'] == 1

    def test_owner_sees_empty_state(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/offers/listing/1'):
            session['user_id'] = 2
            response, status = get_listing_offers(1)
            assert status == 200
            assert response.get_json()['total_offers'] == 0

    def test_non_owner_returns_403(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/offers/listing/1'):
            session['user_id'] = 1
            response, status = get_listing_offers(1)
            assert status == 403

    def test_unauthenticated_returns_401(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/offers/listing/1'):
            response, status = get_listing_offers(1)
            assert status == 401


# ---------------------------------------------------------------------------
# accept_offer — US-13
# ---------------------------------------------------------------------------

class TestAcceptOffer:
    def test_valid_accept_returns_200_and_creates_transaction(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1)

        with app.test_request_context(f'/api/offers/{offer_id}/accept', method='PUT'):
            session['user_id'] = 2
            response, status = accept_offer(offer_id)
            assert status == 200
            assert response.get_json()['transaction_id'] is not None

    def test_unauthenticated_returns_401(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1)

        with app.test_request_context(f'/api/offers/{offer_id}/accept', method='PUT'):
            response, status = accept_offer(offer_id)
            assert status == 401

    def test_nonexistent_offer_returns_404(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/offers/999/accept', method='PUT'):
            session['user_id'] = 2
            response, status = accept_offer(999)
            assert status == 404

    def test_failed_transaction_creation_rolls_back_and_returns_500(self, app, monkeypatch):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1)

        def _boom(_offer, _conn):
            raise ValueError("simulated failure")

        monkeypatch.setattr('app.offers.routes._create_transaction', _boom)

        with app.test_request_context(f'/api/offers/{offer_id}/accept', method='PUT'):
            session['user_id'] = 2
            response, status = accept_offer(offer_id)
            assert status == 500


# ---------------------------------------------------------------------------
# reject_offer — US-22
# ---------------------------------------------------------------------------

class TestRejectOffer:
    def test_valid_reject_returns_200(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1)

        with app.test_request_context(f'/api/offers/{offer_id}/reject', method='PUT'):
            session['user_id'] = 2
            response, status = reject_offer(offer_id)
            assert status == 200
            assert response.get_json()['status'] == 'rejected'

    def test_unauthenticated_returns_401(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1)

        with app.test_request_context(f'/api/offers/{offer_id}/reject', method='PUT'):
            response, status = reject_offer(offer_id)
            assert status == 401

    def test_already_rejected_offer_returns_409(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1, status='rejected')

        with app.test_request_context(f'/api/offers/{offer_id}/reject', method='PUT'):
            session['user_id'] = 2
            response, status = reject_offer(offer_id)
            assert status == 409

    def test_failed_reject_rolls_back_and_returns_500(self, app, monkeypatch):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1)

        class _FailingCommitConn:
            """Wraps the real connection but fails on commit() — sqlite3.
            Connection is an immutable C type, so instance/class patching
            isn't possible; this wrapper is the equivalent workaround.
            """
            def __init__(self, real_conn):
                self._real = real_conn

            def execute(self, *args, **kwargs):
                return self._real.execute(*args, **kwargs)

            def commit(self):
                raise ValueError("simulated failure")

            def rollback(self):
                return self._real.rollback()

        with app.test_request_context(f'/api/offers/{offer_id}/reject', method='PUT'):
            session['user_id'] = 2
            real_conn = get_db()
            monkeypatch.setattr(
                'app.offers.routes.get_db', lambda: _FailingCommitConn(real_conn)
            )
            response, status = reject_offer(offer_id)
            assert status == 500


# ---------------------------------------------------------------------------
# get_my_offers — US-22 AC4/US-33
# ---------------------------------------------------------------------------

class TestGetMyOffers:
    def test_authenticated_with_offers_returns_200(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            _insert_offer(db, listing_id=1, buyer_id=1)

        with app.test_request_context('/api/offers/mine'):
            session['user_id'] = 1
            response, status = get_my_offers()
            assert status == 200
            assert response.get_json()['total_offers'] == 1

    def test_authenticated_empty_state(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/offers/mine'):
            session['user_id'] = 1
            response, status = get_my_offers()
            assert status == 200
            assert 'message' in response.get_json()

    def test_unauthenticated_returns_401(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/offers/mine'):
            response, status = get_my_offers()
            assert status == 401


# ---------------------------------------------------------------------------
# get_transaction_detail — US-42/US-43
# ---------------------------------------------------------------------------

class TestGetTransactionDetail:
    def test_participant_sees_detail(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1, status='accepted')
            transaction_id = _insert_transaction(db, offer_id, 1, seller_id=2, buyer_id=1)

        with app.test_request_context(f'/api/transactions/{transaction_id}'):
            session['user_id'] = 1
            response, status = get_transaction_detail(transaction_id)
            assert status == 200
            assert response.get_json()['role'] == 'buyer'

    def test_non_participant_returns_404(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            seed_user(db, 3, display_name='Unrelated',
                      email='unrelated@mymail.nyp.edu.sg', contact_number='91112222')
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1, status='accepted')
            transaction_id = _insert_transaction(db, offer_id, 1, seller_id=2, buyer_id=1)

        with app.test_request_context(f'/api/transactions/{transaction_id}'):
            session['user_id'] = 3
            response, status = get_transaction_detail(transaction_id)
            assert status == 404

    def test_unauthenticated_returns_401(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/transactions/1'):
            response, status = get_transaction_detail(1)
            assert status == 401


# ---------------------------------------------------------------------------
# get_transaction_history — US-23/US-32
# ---------------------------------------------------------------------------

class TestGetTransactionHistory:
    def test_authenticated_returns_200(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1, status='accepted')
            _insert_transaction(db, offer_id, 1, seller_id=2, buyer_id=1)

        with app.test_request_context('/api/transactions'):
            session['user_id'] = 1
            response, status = get_transaction_history()
            assert status == 200
            assert response.get_json()['total_transactions'] == 1

    def test_unauthenticated_returns_401(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/api/transactions'):
            response, status = get_transaction_history()
            assert status == 401


# ---------------------------------------------------------------------------
# Page routes — my_offers_page / transaction_history_page / transaction_detail_page
# ---------------------------------------------------------------------------

class TestPageRoutes:
    def test_my_offers_page_authenticated_renders(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/offers/mine'):
            session['user_id'] = 1
            response = my_offers_page()
            assert isinstance(response, str) and len(response) > 0

    def test_my_offers_page_unauthenticated_redirects(self, app):
        with app.test_request_context('/offers/mine'):
            response = my_offers_page()
            assert response.status_code == 302
            assert '/login' in response.headers['Location']

    def test_transaction_history_page_authenticated_renders(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/transactions'):
            session['user_id'] = 1
            response = transaction_history_page()
            assert isinstance(response, str) and len(response) > 0

    def test_transaction_history_page_unauthenticated_redirects(self, app):
        with app.test_request_context('/transactions'):
            response = transaction_history_page()
            assert response.status_code == 302
            assert '/login' in response.headers['Location']

    def test_transaction_detail_page_authenticated_renders(self, app):
        with app.app_context():
            _seed_basic(get_db())

        with app.test_request_context('/transactions/1'):
            session['user_id'] = 1
            response = transaction_detail_page(1)
            assert isinstance(response, str) and len(response) > 0

    def test_transaction_detail_page_unauthenticated_redirects(self, app):
        with app.test_request_context('/transactions/1'):
            response = transaction_detail_page(1)
            assert response.status_code == 302
            assert '/login' in response.headers['Location']
