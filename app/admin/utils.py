"""Pure helpers and constants for the Admin epic (US-05, US-08).

These are framework-free so they can be unit-tested in isolation.
"""

REPORT_STATUS_PENDING = 'PENDING'
REPORT_STATUS_RESOLVED = 'RESOLVED'

# US-05: a removed listing is set to this status; the public listings query
# (app/listings/routes.py) only returns status = 'active', so it disappears.
LISTING_STATUS_REMOVED = 'removed'

ACCOUNT_STATUS_ACTIVE = 'active'
ACCOUNT_STATUS_SUSPENDED = 'suspended'

ADMIN_PROTECTED_MESSAGE = 'Admin accounts cannot be suspended.'


def serialize_report(row):
    """Convert a joined reports row into the admin API response shape."""
    return {
        'id': row['id'],
        'listing_id': row['listing_id'],
        'listing_title': row['listing_title'],
        'reporter_id': row['reporter_id'],
        'reporter_name': row['reporter_name'],
        'reason': row['reason'],
        'description': row['description'],
        'status': row['status'],
        'submitted_at': row['submitted_at'],
    }


def serialize_user(row):
    """Convert a users row into the admin API response shape (no secrets)."""
    return {
        'id': row['id'],
        'student_id': row['student_id'],
        'display_name': row['display_name'],
        'email': row['email'],
        'is_admin': bool(row['is_admin']),
        'account_status': row['account_status'],
    }
