"""Unit tests for US-19 review-submission logic (Sprint 2 test plan).

White-box tests for the named helpers in the test plan's Test Items:
  - validate_rating()              (US-19 AC5)
  - enforce_review_authorisation() (US-19 AC4)
  - check_duplicate_review()       (US-19 AC6)
"""
from app.reviews.utils import (
    validate_rating,
    enforce_review_authorisation,
    check_duplicate_review,
)
from tests.conftest import seed_user, seed_transaction, seed_review


# ---------------------------------------------------------------------------
# validate_rating — US-19 AC5 (integer 1-5 only)
# ---------------------------------------------------------------------------

def test_validate_rating_accepts_1_to_5():
    assert all(validate_rating(r) for r in (1, 2, 3, 4, 5))


def test_validate_rating_rejects_out_of_range():
    assert not validate_rating(0)
    assert not validate_rating(6)
    assert not validate_rating(-3)


def test_validate_rating_rejects_non_int():
    assert not validate_rating(3.5)   # float
    assert not validate_rating('4')   # string
    assert not validate_rating(None)  # missing


def test_validate_rating_rejects_bool():
    """JSON true/false must NOT be accepted as 1/0 (bool subclasses int)."""
    assert not validate_rating(True)
    assert not validate_rating(False)


# ---------------------------------------------------------------------------
# enforce_review_authorisation — US-19 AC4 (only participants, returns reviewee)
# ---------------------------------------------------------------------------

def test_enforce_auth_buyer_reviews_seller():
    txn = {'buyer_id': 1, 'seller_id': 2}
    assert enforce_review_authorisation(txn, 1) == 2


def test_enforce_auth_seller_reviews_buyer():
    txn = {'buyer_id': 1, 'seller_id': 2}
    assert enforce_review_authorisation(txn, 2) == 1


def test_enforce_auth_non_participant_returns_none():
    txn = {'buyer_id': 1, 'seller_id': 2}
    assert enforce_review_authorisation(txn, 3) is None


# ---------------------------------------------------------------------------
# check_duplicate_review — US-19 AC6 (one review per transaction per reviewer)
# ---------------------------------------------------------------------------

def test_check_duplicate_false_when_no_review(app):
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_transaction(db, 1, buyer_id=1, seller_id=2, status='ACCEPTED')
        assert check_duplicate_review(db, 1, 1) is False


def test_check_duplicate_true_when_review_exists(app):
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_transaction(db, 1, buyer_id=1, seller_id=2, status='ACCEPTED')
        seed_review(db, 1, reviewer_id=1, reviewee_id=2, rating=4)
        assert check_duplicate_review(db, 1, 1) is True
