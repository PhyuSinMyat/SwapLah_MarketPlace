"""API tests — POST /api/reviews — US-19.

TC IDs map 1:1 to AC1–AC10 from the wiki test plan.
Test isolation: each test uses its own in-memory DB via the `app` fixture.
"""
import pytest
from tests.conftest import seed_user, seed_transaction, seed_review


def _post(client, payload):
    return client.post('/api/reviews', json=payload)


# ---------------------------------------------------------------------------
# TC-REV-001: Buyer reviews seller on ACCEPTED transaction
# ---------------------------------------------------------------------------

def test_tc_rev_001_buyer_reviews_seller(auth_client, app):
    """AC1: buyer submits a valid review → 201."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_transaction(db, 1, buyer_id=1, seller_id=2, status='ACCEPTED')

    resp = _post(auth_client, {'transaction_id': 1, 'rating': 4, 'comment': 'Good deal'})
    assert resp.status_code == 201


# ---------------------------------------------------------------------------
# TC-REV-002: Seller reviews buyer on ACCEPTED transaction
# ---------------------------------------------------------------------------

def test_tc_rev_002_seller_reviews_buyer(app, client):
    """AC1: seller submits a valid review → 201."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_transaction(db, 1, buyer_id=1, seller_id=2, status='ACCEPTED')

    with client.session_transaction() as sess:
        sess['user_id'] = 2  # seller logs in

    resp = _post(client, {'transaction_id': 1, 'rating': 5})
    assert resp.status_code == 201


# ---------------------------------------------------------------------------
# TC-REV-003: PENDING transaction → 400
# ---------------------------------------------------------------------------

def test_tc_rev_003_pending_transaction_rejected(auth_client, app):
    """AC3: transaction status PENDING → 400."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_transaction(db, 1, buyer_id=1, seller_id=2, status='PENDING')

    resp = _post(auth_client, {'transaction_id': 1, 'rating': 3})
    assert resp.status_code == 400


# ---------------------------------------------------------------------------
# TC-REV-004: REJECTED transaction → 400
# ---------------------------------------------------------------------------

def test_tc_rev_004_rejected_transaction_rejected(auth_client, app):
    """AC3: transaction status REJECTED → 400."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_transaction(db, 1, buyer_id=1, seller_id=2, status='REJECTED')

    resp = _post(auth_client, {'transaction_id': 1, 'rating': 3})
    assert resp.status_code == 400


# ---------------------------------------------------------------------------
# TC-REV-005: Non-participant reviewer → 403
# ---------------------------------------------------------------------------

def test_tc_rev_005_non_participant_forbidden(app, client):
    """AC4: user who is not buyer or seller → 403."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_user(db, 3, 'Stranger')
        seed_transaction(db, 1, buyer_id=1, seller_id=2, status='ACCEPTED')

    with client.session_transaction() as sess:
        sess['user_id'] = 3  # not a participant

    resp = _post(client, {'transaction_id': 1, 'rating': 4})
    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# TC-REV-006: Rating out of range → 400
# ---------------------------------------------------------------------------

def test_tc_rev_006_rating_zero_invalid(auth_client, app):
    """AC5: rating=0 → 400."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_transaction(db, 1, buyer_id=1, seller_id=2, status='ACCEPTED')

    resp = _post(auth_client, {'transaction_id': 1, 'rating': 0})
    assert resp.status_code == 400


def test_tc_rev_006_rating_six_invalid(auth_client, app):
    """AC5: rating=6 → 400."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_transaction(db, 1, buyer_id=1, seller_id=2, status='ACCEPTED')

    resp = _post(auth_client, {'transaction_id': 1, 'rating': 6})
    assert resp.status_code == 400


def test_tc_rev_006_rating_float_invalid(auth_client, app):
    """AC5: rating=3.5 (float, not int) → 400."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_transaction(db, 1, buyer_id=1, seller_id=2, status='ACCEPTED')

    resp = _post(auth_client, {'transaction_id': 1, 'rating': 3.5})
    assert resp.status_code == 400


def test_tc_rev_006_rating_bool_invalid(auth_client, app):
    """AC5: rating=true (JSON bool) must NOT be accepted as rating 1 → 400."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_transaction(db, 1, buyer_id=1, seller_id=2, status='ACCEPTED')

    resp = _post(auth_client, {'transaction_id': 1, 'rating': True})
    assert resp.status_code == 400


# ---------------------------------------------------------------------------
# TC-REV-007: Comment is optional
# ---------------------------------------------------------------------------

def test_tc_rev_007_comment_is_optional(auth_client, app):
    """AC6: review without comment field → 201."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_transaction(db, 1, buyer_id=1, seller_id=2, status='ACCEPTED')

    resp = _post(auth_client, {'transaction_id': 1, 'rating': 5})
    assert resp.status_code == 201


# ---------------------------------------------------------------------------
# TC-REV-008: Duplicate review → 409
# ---------------------------------------------------------------------------

def test_tc_rev_008_duplicate_review_conflict(auth_client, app):
    """AC7: submitting a second review for the same transaction → 409."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')
        seed_user(db, 2, 'Seller')
        seed_transaction(db, 1, buyer_id=1, seller_id=2, status='ACCEPTED')
        seed_review(db, 1, reviewer_id=1, reviewee_id=2, rating=4)

    resp = _post(auth_client, {'transaction_id': 1, 'rating': 5})
    assert resp.status_code == 409


# ---------------------------------------------------------------------------
# TC-REV-009: Unauthenticated → 401
# ---------------------------------------------------------------------------

def test_tc_rev_009_unauthenticated_returns_401(client):
    """AC8: no session → 401 with empty body."""
    resp = _post(client, {'transaction_id': 1, 'rating': 3})
    assert resp.status_code == 401
    assert resp.data == b''


# ---------------------------------------------------------------------------
# TC-REV-010: Non-existent transaction → 404
# ---------------------------------------------------------------------------

def test_tc_rev_010_nonexistent_transaction(auth_client, app):
    """AC9: transaction_id does not exist → 404."""
    with app.app_context():
        from app.db import get_db
        db = get_db()
        seed_user(db, 1, 'Buyer')

    resp = _post(auth_client, {'transaction_id': 9999, 'rating': 3})
    assert resp.status_code == 404
