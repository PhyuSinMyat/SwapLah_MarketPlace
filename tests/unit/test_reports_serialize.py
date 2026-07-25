"""Unit tests — pure helpers for the Reporting epic (app/reports/validators.py)."""
from app.reports.validators import serialize_report, APPROVED_REPORT_REASONS


def test_serialize_report_shape_and_values():
    row = {
        'id': 7, 'listing_id': 3, 'listing_title': 'Desk Lamp',
        'reporter_id': 5, 'reason': 'Spam', 'description': 'bad',
        'status': 'PENDING', 'submitted_at': '2026-06-13 10:00:00',
    }
    out = serialize_report(row)
    assert out['listing_title'] == 'Desk Lamp'
    assert out['reporter_id'] == 5
    assert out['status'] == 'PENDING'
    assert set(out) == {
        'id', 'listing_id', 'listing_title', 'reporter_id',
        'reason', 'description', 'status', 'submitted_at',
    }


def test_whitelist_contains_expected_reasons():
    assert 'Spam' in APPROVED_REPORT_REASONS
    assert 'Other' in APPROVED_REPORT_REASONS
    assert 'Not on the whitelist' not in APPROVED_REPORT_REASONS
