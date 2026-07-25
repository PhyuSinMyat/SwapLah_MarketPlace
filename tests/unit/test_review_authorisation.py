"""Unit tests for the pure authorisation/validation helpers in
app/reviews/utils.py — extracted from app/reviews/routes.py.

Pure-function tests — no Flask app context or database needed.
"""

from app.reviews.utils import (
    evaluate_transaction_reviewability,
    validate_comment,
    validate_submit_review_body,
    build_review_list,
    evaluate_response_authorisation,
    evaluate_report_authorisation,
    REVIEWABLE_STATUSES,
)


# ---------------------------------------------------------------------------
# evaluate_transaction_reviewability — US-19 AC1/AC2
# ---------------------------------------------------------------------------

def test_reviewability_none_transaction_not_found():
    assert evaluate_transaction_reviewability(None) == ('Transaction not found', 404)


def test_reviewability_rejects_non_completed_status():
    txn = {'status': 'pending'}
    assert evaluate_transaction_reviewability(txn) == ('Transaction is not completed', 400)


def test_reviewability_accepts_completed_case_insensitive():
    assert evaluate_transaction_reviewability({'status': 'COMPLETED'}) is None
    assert evaluate_transaction_reviewability({'status': 'Accepted'}) is None


def test_reviewable_statuses_matches_expected_set():
    assert REVIEWABLE_STATUSES == {'completed', 'accepted'}


# ---------------------------------------------------------------------------
# validate_comment — US-19
# ---------------------------------------------------------------------------

def test_comment_none_is_valid():
    assert validate_comment(None) is None


def test_comment_within_length_is_valid():
    assert validate_comment('Great seller!') is None


def test_comment_rejects_non_string():
    assert validate_comment(123) == 'comment must be a string'


def test_comment_rejects_over_500_chars():
    err = validate_comment('x' * 501)
    assert err == 'comment must not exceed 500 characters'


# ---------------------------------------------------------------------------
# validate_submit_review_body — US-19
# ---------------------------------------------------------------------------

def test_submit_body_requires_json():
    assert validate_submit_review_body(None) == 'Request body must be JSON'
    assert validate_submit_review_body({}) == 'Request body must be JSON'


def test_submit_body_requires_transaction_id():
    assert validate_submit_review_body({'rating': 5}) == 'transaction_id is required'


def test_submit_body_requires_rating():
    assert validate_submit_review_body({'transaction_id': 1}) == 'rating is required'


def test_submit_body_rejects_invalid_rating():
    err = validate_submit_review_body({'transaction_id': 1, 'rating': 9})
    assert err == 'rating must be an integer between 1 and 5'


def test_submit_body_valid_payload_returns_none():
    assert validate_submit_review_body({'transaction_id': 1, 'rating': 5}) is None


def test_submit_body_delegates_to_comment_validation():
    err = validate_submit_review_body(
        {'transaction_id': 1, 'rating': 5, 'comment': 123}
    )
    assert err == 'comment must be a string'


# ---------------------------------------------------------------------------
# build_review_list — US-09/US-39
# ---------------------------------------------------------------------------

def test_build_review_list_defaults_blank_comment():
    rows = [{
        'reviewer_name': 'Alice', 'rating': 5, 'created_at': '2026-07-01',
        'comment': None, 'response_text': None, 'response_date': None,
    }]
    result = build_review_list(rows)
    assert result[0]['comment'] == 'No comment.'
    assert result[0]['response'] is None


def test_build_review_list_includes_seller_response():
    rows = [{
        'reviewer_name': 'Alice', 'rating': 5, 'created_at': '2026-07-01',
        'comment': 'Nice!', 'response_text': 'Thank you!', 'response_date': '2026-07-02',
    }]
    result = build_review_list(rows)
    assert result[0]['response'] == {'text': 'Thank you!', 'date': '2026-07-02'}


# ---------------------------------------------------------------------------
# evaluate_response_authorisation — US-39 AC2
# ---------------------------------------------------------------------------

def test_response_auth_review_not_found():
    assert evaluate_response_authorisation(None, 1) == ('Review not found', 404)


def test_response_auth_rejects_non_reviewee():
    review = {'reviewee_id': 2}
    assert evaluate_response_authorisation(review, 1) == (
        'Only the reviewed seller may respond', 403
    )


def test_response_auth_allows_reviewee():
    review = {'reviewee_id': 1}
    assert evaluate_response_authorisation(review, 1) is None


# ---------------------------------------------------------------------------
# evaluate_report_authorisation — US-50 AC3
# ---------------------------------------------------------------------------

def test_report_auth_review_not_found():
    assert evaluate_report_authorisation(None, 1) == ('Review not found', 404)


def test_report_auth_rejects_own_review():
    review = {'reviewer_id': 1}
    assert evaluate_report_authorisation(review, 1) == (
        'You cannot report your own review', 403
    )


def test_report_auth_allows_others_review():
    review = {'reviewer_id': 2}
    assert evaluate_report_authorisation(review, 1) is None
