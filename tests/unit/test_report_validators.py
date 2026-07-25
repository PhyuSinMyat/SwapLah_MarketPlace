"""Unit tests for app/reports/validators.py.

Pure-function tests — no Flask app context or database needed. These
were previously untested branches inline in app/reports/routes.py's
_validate_listing(), now extracted into their own pure functions.
"""

from app.reports.validators import (
    validate_report_required_fields,
    validate_report_reason,
    validate_report_description,
    validate_report_ownership,
    build_reports_response,
    MAX_REPORT_DESCRIPTION_LENGTH,
)


# ---------------------------------------------------------------------------
# validate_report_required_fields — AC3
# ---------------------------------------------------------------------------

def test_required_fields_none_missing():
    data = {'listing_id': 1, 'reason': 'Spam', 'description': 'bad listing'}
    assert validate_report_required_fields(data) == []


def test_required_fields_reports_all_missing():
    assert validate_report_required_fields({}) == ['listing_id', 'reason', 'description']


def test_required_fields_reports_partial_missing():
    data = {'listing_id': 1}
    assert validate_report_required_fields(data) == ['reason', 'description']


# ---------------------------------------------------------------------------
# validate_report_reason — AC5
# ---------------------------------------------------------------------------

def test_reason_accepts_approved_value():
    assert validate_report_reason('Spam') is None


def test_reason_rejects_unapproved_value():
    err = validate_report_reason('Not a real reason')
    assert err == 'Invalid reason. Please select a valid option.'


# ---------------------------------------------------------------------------
# validate_report_description — A05:2025 length bound
# ---------------------------------------------------------------------------

def test_description_accepts_within_limit():
    assert validate_report_description('a normal description') is None


def test_description_rejects_over_limit():
    err = validate_report_description('x' * (MAX_REPORT_DESCRIPTION_LENGTH + 1))
    assert err == f'Description must not exceed {MAX_REPORT_DESCRIPTION_LENGTH} characters'


# ---------------------------------------------------------------------------
# validate_report_ownership — AC6
# ---------------------------------------------------------------------------

def test_ownership_rejects_reporting_own_listing():
    err = validate_report_ownership(listing_seller_id=1, current_user_id=1)
    assert err == 'You cannot report your own listing.'


def test_ownership_allows_reporting_others_listing():
    assert validate_report_ownership(listing_seller_id=1, current_user_id=2) is None


# ---------------------------------------------------------------------------
# build_reports_response — US-18 empty state
# ---------------------------------------------------------------------------

def test_empty_reports_returns_message():
    result = build_reports_response([])
    assert result == {'message': 'You have not submitted any reports.', 'reports': []}


def test_non_empty_reports_has_no_message_key():
    reports = [{'id': 1}]
    result = build_reports_response(reports)
    assert result == {'reports': reports}
