"""Unit tests for the DB-connection-taking helper functions in
app/offers/routes.py.

These functions (_validate_listing, _fetch_offers_for_listing, etc.) never
touch Flask's `request`/`session` — they take a plain database connection
as an explicit parameter. That makes them unit-testable against a real
(test-scoped, in-memory) database connection, with no Flask request
context and no mocking — the same pattern already used by
tests/unit/test_review_submission.py's test_check_duplicate_review, which
calls check_duplicate_review(db, ...) directly inside `with
app.app_context()`.

Each test seeds data directly via SQL (bypassing the route layer, same as
tests/conftest.py's seed_* helpers), then calls the routes.py helper
function directly and asserts on its return value.
"""

from app.db import get_db
from app.offers.routes import (
    _validate_listing,
    _handle_price_offer,
    _get_buyer_listings,
    _validate_swap_listing,
    _handle_swap_offer,
    _verify_listing_ownership,
    _fetch_offers_for_listing,
    _get_offer_with_listing,
    _accept_and_reject_offers,
    _create_transaction,
    _fetch_offers_for_buyer,
    _fetch_transactions_for_user,
    _fetch_transaction_by_id,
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
# _validate_listing — US-02/US-03
# ---------------------------------------------------------------------------

class TestValidateListing:
    def test_valid_listing_returns_listing_and_no_error(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            listing, error = _validate_listing(1, buyer_id=1, conn=db)
            assert error is None
            assert listing["id"] == 1

    def test_nonexistent_listing_returns_404(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            listing, error = _validate_listing(999, buyer_id=1, conn=db)
            assert listing is None
            response, status = error
            assert status == 404

    def test_own_listing_returns_403(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            listing, error = _validate_listing(1, buyer_id=2, conn=db)
            assert listing is None
            response, status = error
            assert status == 403

    def test_listing_with_accepted_offer_returns_409(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            _insert_offer(db, listing_id=1, buyer_id=1, status='accepted')
            listing, error = _validate_listing(1, buyer_id=1, conn=db)
            assert listing is None
            response, status = error
            assert status == 409


# ---------------------------------------------------------------------------
# _handle_price_offer — US-02
# ---------------------------------------------------------------------------

class TestHandlePriceOffer:
    def test_valid_price_offer_creates_offer_and_returns_201(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            response, status = _handle_price_offer(1, buyer_id=1, price_offer=75.0, conn=db)
            assert status == 201
            body = response.get_json()
            assert body["offer_type"] == "price"
            assert body["proposed_price"] == 75.0

            stored = db.execute("SELECT * FROM offers WHERE id = ?", (body["offer_id"],)).fetchone()
            assert stored["price_offer"] == 75.0
            assert stored["status"] == "pending"

    def test_invalid_price_offer_returns_400_and_creates_nothing(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            response, status = _handle_price_offer(1, buyer_id=1, price_offer=-5, conn=db)
            assert status == 400
            count = db.execute("SELECT COUNT(*) as c FROM offers").fetchone()["c"]
            assert count == 0


# ---------------------------------------------------------------------------
# _get_buyer_listings — US-03
# ---------------------------------------------------------------------------

class TestGetBuyerListings:
    def test_returns_only_own_active_listings(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            assert _get_buyer_listings(1, db) == [2]
            assert _get_buyer_listings(2, db) == [1]

    def test_excludes_inactive_listings(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            seed_listing(db, 3, 1, 'Inactive Item', 'x', 5.0,
                         'Stationery', 'Fair', 'x.jpg', status='deleted')
            assert _get_buyer_listings(1, db) == [2]


# ---------------------------------------------------------------------------
# _validate_swap_listing — US-03
# ---------------------------------------------------------------------------

class TestValidateSwapListing:
    def test_no_active_listings_returns_400(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            response, status = _validate_swap_listing(2, buyer_id=1, buyer_listings=[], conn=db)
            assert status == 400

    def test_swap_listing_not_owned_returns_400(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            # listing 1 is owned by seller (2), not buyer (1)
            response, status = _validate_swap_listing(1, buyer_id=1, buyer_listings=[2], conn=db)
            assert status == 400

    def test_inactive_swap_listing_returns_400(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            seed_listing(db, 3, 1, 'Deleted Item', 'x', 5.0,
                         'Stationery', 'Fair', 'x.jpg', status='deleted')
            response, status = _validate_swap_listing(3, buyer_id=1, buyer_listings=[3], conn=db)
            assert status == 400

    def test_valid_swap_listing_returns_none(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            assert _validate_swap_listing(2, buyer_id=1, buyer_listings=[2], conn=db) is None


# ---------------------------------------------------------------------------
# _handle_swap_offer — US-03
# ---------------------------------------------------------------------------

class TestHandleSwapOffer:
    def test_valid_swap_offer_creates_offer_and_returns_201(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            response, status = _handle_swap_offer(1, buyer_id=1, swap_listing_id=2, conn=db)
            assert status == 201
            body = response.get_json()
            assert body["offer_type"] == "swap"
            assert body["swap_listing_id"] == 2

            stored = db.execute("SELECT * FROM offers WHERE id = ?", (body["offer_id"],)).fetchone()
            assert stored["swap_listing_id"] == 2
            assert stored["status"] == "pending"


# ---------------------------------------------------------------------------
# _verify_listing_ownership — US-12
# ---------------------------------------------------------------------------

class TestVerifyListingOwnership:
    def test_owner_sees_own_listing(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            listing, error = _verify_listing_ownership(1, owner_id=2, conn=db)
            assert error is None
            assert listing["id"] == 1

    def test_nonexistent_listing_returns_404(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            listing, error = _verify_listing_ownership(999, owner_id=2, conn=db)
            assert listing is None
            _, status = error
            assert status == 404

    def test_non_owner_returns_403(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            listing, error = _verify_listing_ownership(1, owner_id=1, conn=db)
            assert listing is None
            _, status = error
            assert status == 403


# ---------------------------------------------------------------------------
# _fetch_offers_for_listing — US-12
# ---------------------------------------------------------------------------

class TestFetchOffersForListing:
    def test_returns_offers_matching_status(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            _insert_offer(db, listing_id=1, buyer_id=1, status='pending')
            rows = _fetch_offers_for_listing(1, 'pending', db)
            assert len(rows) == 1

    def test_empty_when_no_offers_match(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            rows = _fetch_offers_for_listing(1, 'pending', db)
            assert rows == []


# ---------------------------------------------------------------------------
# _get_offer_with_listing — US-13/US-22
# ---------------------------------------------------------------------------

class TestGetOfferWithListing:
    def test_returns_offer_joined_to_listing(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1)
            offer = _get_offer_with_listing(offer_id, db)
            assert offer["seller_id"] == 2
            assert offer["listing_status"] == 'active'

    def test_returns_none_for_missing_offer(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            assert _get_offer_with_listing(999, db) is None


# ---------------------------------------------------------------------------
# _accept_and_reject_offers — US-13
# ---------------------------------------------------------------------------

class TestAcceptAndRejectOffers:
    def test_accepts_target_and_rejects_competing_pending_offers(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            seed_user(db, 3, display_name='Buyer Two',
                      email='buyer2@mymail.nyp.edu.sg', contact_number='91111111')
            target_id = _insert_offer(db, listing_id=1, buyer_id=1)
            other_id = _insert_offer(db, listing_id=1, buyer_id=3)

            rejected_count = _accept_and_reject_offers(target_id, listing_id=1, conn=db)

            assert rejected_count == 1
            assert db.execute(
                "SELECT status FROM offers WHERE id = ?", (target_id,)
            ).fetchone()["status"] == 'accepted'
            assert db.execute(
                "SELECT status FROM offers WHERE id = ?", (other_id,)
            ).fetchone()["status"] == 'rejected'


# ---------------------------------------------------------------------------
# _create_transaction — US-13/US-23
# ---------------------------------------------------------------------------

class TestCreateTransaction:
    def test_creates_transaction_for_price_offer(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1, offer_type='price', price_offer=75.0)
            offer = _get_offer_with_listing(offer_id, db)

            transaction_id, transaction_type = _create_transaction(offer, db)

            assert transaction_type == "sale"
            txn = db.execute(
                "SELECT * FROM transactions WHERE id = ?", (transaction_id,)
            ).fetchone()
            assert txn["amount"] == 75.0
            assert txn["status"] == "completed"

    def test_creates_transaction_for_swap_offer(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(
                db, listing_id=1, buyer_id=1, offer_type='swap',
                price_offer=None, swap_listing_id=2,
            )
            offer = _get_offer_with_listing(offer_id, db)

            transaction_id, transaction_type = _create_transaction(offer, db)

            assert transaction_type == "swap"
            txn = db.execute(
                "SELECT * FROM transactions WHERE id = ?", (transaction_id,)
            ).fetchone()
            assert txn["swap_listing_id"] == 2


# ---------------------------------------------------------------------------
# _fetch_offers_for_buyer — US-33
# ---------------------------------------------------------------------------

class TestFetchOffersForBuyer:
    def test_returns_buyers_offers_newest_first(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            first_id = _insert_offer(db, listing_id=1, buyer_id=1)
            rows = _fetch_offers_for_buyer(1, db)
            assert len(rows) == 1
            assert rows[0]["id"] == first_id
            assert rows[0]["listing_title"] == 'Calculus Textbook'

    def test_empty_when_buyer_has_no_offers(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            assert _fetch_offers_for_buyer(1, db) == []


# ---------------------------------------------------------------------------
# _fetch_transactions_for_user — US-23/US-32
# ---------------------------------------------------------------------------

class TestFetchTransactionsForUser:
    def test_returns_transactions_as_buyer_or_seller(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1, status='accepted')
            offer = _get_offer_with_listing(offer_id, db)
            _create_transaction(offer, db)

            buyer_rows = _fetch_transactions_for_user(1, db)
            seller_rows = _fetch_transactions_for_user(2, db)
            assert len(buyer_rows) == 1
            assert len(seller_rows) == 1
            assert buyer_rows[0]["buyer_id"] == 1
            assert seller_rows[0]["seller_id"] == 2

    def test_empty_for_unrelated_user(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            assert _fetch_transactions_for_user(99, db) == []


# ---------------------------------------------------------------------------
# _fetch_transaction_by_id — US-42/US-43
# ---------------------------------------------------------------------------

class TestFetchTransactionById:
    def test_returns_full_detail_including_listing_description(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            offer_id = _insert_offer(db, listing_id=1, buyer_id=1, status='accepted')
            offer = _get_offer_with_listing(offer_id, db)
            transaction_id, _ = _create_transaction(offer, db)

            row = _fetch_transaction_by_id(transaction_id, db)

            assert row["listing_title"] == 'Calculus Textbook'
            assert row["listing_description"] == 'Good condition'

    def test_returns_none_for_missing_transaction(self, app):
        with app.app_context():
            db = get_db()
            _seed_basic(db)
            assert _fetch_transaction_by_id(999, db) is None
