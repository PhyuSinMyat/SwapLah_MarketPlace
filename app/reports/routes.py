"""Report API endpoints — Reporting epic.

US-15  POST /api/reports        — report an inappropriate listing
US-18  GET  /api/reports/me     — view your own submitted reports

Auth matches the app's API convention (session['user_id'], see reviews/listings):
  not logged in -> 401 (empty body).
Reports are stored in the `reports` table (created by the Admin epic, app/db.py).
All SQL is parameterized (DoD: no string-built queries).
"""
from flask import request, jsonify, session

from app.db import get_db
from . import reports_bp

# Exact strings required by the acceptance criteria
LISTING_NOT_FOUND = 'Listing not found.'
INVALID_REASON = 'Invalid reason. Please select a valid option.'
CANNOT_REPORT_OWN = 'You cannot report your own listing.'
NO_REPORTS_MESSAGE = 'You have not submitted any reports.'

REQUIRED_FIELDS = ('listing_id', 'reason', 'description')
APPROVED_REPORT_REASONS = (
    'Spam',
    'Inappropriate Content',
    'Fraud',
    'Misleading Information',
    'Other',
)
REPORT_STATUS_PENDING = 'PENDING'
LISTING_STATUS_REMOVED = 'removed'

# Maximum lengths for report text fields (A05:2025).
MAX_REPORT_DESCRIPTION_LENGTH = 1000


# ---------------------------------------------------------------------------
# Auth + serialization helpers
# ---------------------------------------------------------------------------

def _current_user_id():
    """Return the logged-in user's id, or None."""
    return session.get('user_id')


def _api_auth_required():
    """Return an empty 401 response if not logged in, else None."""
    if not _current_user_id():
        return '', 401
    return None


def _serialize_report(row):
    """Convert a joined reports row into the API response shape."""
    # Intentionally distinct from admin.utils.serialize_report (that one also
    # carries reporter_name for the admin queue); the small overlap is expected.
    # pylint: disable=duplicate-code
    return {
        'id': row['id'],
        'listing_id': row['listing_id'],
        'listing_title': row['listing_title'],
        'reporter_id': row['reporter_id'],
        'reason': row['reason'],
        'description': row['description'],
        'status': row['status'],
        'submitted_at': row['submitted_at'],
    }


def _fetch_report(db, report_id):
    """Return one report joined to its listing title."""
    return db.execute(
        'SELECT rep.id, rep.listing_id, rep.reporter_id, rep.reason, '
        '       rep.description, rep.status, rep.submitted_at, '
        '       l.title AS listing_title '
        'FROM reports rep JOIN listings l ON l.id = rep.listing_id '
        'WHERE rep.id = ?',
        (report_id,),
    ).fetchone()


# ---------------------------------------------------------------------------
# US-15 — POST /api/reports
# ---------------------------------------------------------------------------

def _validate_listing(db, data):
    """Return (listing_row, error_tuple). One of the two is always None.

    Enforces AC3 (required fields), AC4 (listing exists / not removed),
    AC6 (not your own), AC5 (reason whitelist) — in that order.
    """
    missing = [field for field in REQUIRED_FIELDS if not data.get(field)]
    if missing:
        return None, (jsonify({
            'error': f"Missing required field(s): {', '.join(missing)}",
            'missing_fields': missing,
        }), 400)

    try:
        listing_id = int(data['listing_id'])
    except (ValueError, TypeError):
        return None, (jsonify({'error': LISTING_NOT_FOUND}), 404)

    listing = db.execute(
        'SELECT id, seller_id, status FROM listings WHERE id = ?', (listing_id,)
    ).fetchone()
    if listing is None or listing['status'] == LISTING_STATUS_REMOVED:
        return None, (jsonify({'error': LISTING_NOT_FOUND}), 404)

    if listing['seller_id'] == _current_user_id():
        return None, (jsonify({'error': CANNOT_REPORT_OWN}), 403)

    if data['reason'] not in APPROVED_REPORT_REASONS:
        return None, (jsonify({'error': INVALID_REASON}), 400)

    # Length limit on description (A05:2025 — bounds input).
    if len(str(data['description'])) > MAX_REPORT_DESCRIPTION_LENGTH:
        return None, (jsonify({
            'error': f'Description must not exceed {MAX_REPORT_DESCRIPTION_LENGTH} characters'
        }), 400)

    return listing, None


@reports_bp.route('/api/reports', methods=['POST'])
def submit_report():
    """US-15: submit a report against a listing (HTTP 201 on success)."""
    guard = _api_auth_required()
    if guard:
        return guard

    data = request.get_json(silent=True) or {}
    db = get_db()

    listing, err = _validate_listing(db, data)
    if err:
        return err

    cursor = db.execute(  # nosemgrep: python_flask_rule-flask-tainted-sql-string
        'INSERT INTO reports '
        '(listing_id, reporter_id, reason, description, status) '
        'VALUES (?, ?, ?, ?, ?)',
        (listing['id'], _current_user_id(), data['reason'],
         data['description'], REPORT_STATUS_PENDING),
    )
    db.commit()
    return jsonify({
        'message': 'Report submitted successfully.',
        'report': _serialize_report(_fetch_report(db, cursor.lastrowid)),
    }), 201


# ---------------------------------------------------------------------------
# US-18 — GET /api/reports/me
# ---------------------------------------------------------------------------

@reports_bp.route('/api/reports/me', methods=['GET'])
def my_reports():
    """US-18: list the current user's own reports, newest first."""
    guard = _api_auth_required()
    if guard:
        return guard

    db = get_db()
    rows = db.execute(
        'SELECT rep.id, rep.listing_id, rep.reporter_id, rep.reason, '
        '       rep.description, rep.status, rep.submitted_at, '
        '       l.title AS listing_title '
        'FROM reports rep JOIN listings l ON l.id = rep.listing_id '
        'WHERE rep.reporter_id = ? '
        'ORDER BY rep.submitted_at DESC, rep.id DESC',
        (_current_user_id(),),
    ).fetchall()
    reports = [_serialize_report(r) for r in rows]

    if not reports:
        return jsonify({'message': NO_REPORTS_MESSAGE, 'reports': []}), 200
    return jsonify({'reports': reports}), 200
