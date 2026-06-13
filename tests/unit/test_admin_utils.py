"""Unit tests — pure admin helpers (app/admin/utils.py).

No app context or DB: serialize_* take any row that supports row['key'].
"""
from app.admin.utils import serialize_report, serialize_user


def test_serialize_report_shape_and_values():
    row = {
        'id': 5, 'listing_id': 2, 'listing_title': 'Book',
        'reporter_id': 3, 'reporter_name': 'Alice',
        'reason': 'Spam', 'description': 'bad', 'status': 'PENDING',
        'submitted_at': '2026-06-13 10:00:00',
    }
    out = serialize_report(row)
    assert out['listing_title'] == 'Book'
    assert out['reporter_name'] == 'Alice'
    assert out['status'] == 'PENDING'
    assert set(out) == {
        'id', 'listing_id', 'listing_title', 'reporter_id', 'reporter_name',
        'reason', 'description', 'status', 'submitted_at',
    }


def test_serialize_user_hides_secrets_and_coerces_is_admin():
    row = {
        'id': 1, 'student_id': '240001A', 'display_name': 'Alice',
        'email': 'a@mymail.nyp.edu.sg', 'is_admin': 1, 'account_status': 'active',
    }
    out = serialize_user(row)
    assert out['is_admin'] is True            # coerced from SQLite int 1
    assert out['account_status'] == 'active'
    assert 'password_hash' not in out
    assert set(out) == {
        'id', 'student_id', 'display_name', 'email', 'is_admin', 'account_status',
    }


def test_serialize_user_is_admin_false_for_zero():
    row = {
        'id': 2, 'student_id': 'x', 'display_name': 'B', 'email': 'b@x',
        'is_admin': 0, 'account_status': 'suspended',
    }
    assert serialize_user(row)['is_admin'] is False
