"""Admin route handlers — Admin epic (REST/JSON, admin-only).

US-05  Admin Review Reports
    GET  /api/admin/reports                list all reports
    POST /api/admin/reports/<id>/remove    remove listing (status='removed') + resolve
    POST /api/admin/reports/<id>/dismiss   resolve report, listing untouched

US-08  Admin Suspend User
    GET  /api/admin/users                  list all users
    POST /api/admin/users/<id>/suspend     suspend a non-admin user
    POST /api/admin/users/<id>/reinstate   reinstate a suspended user

Auth matches the app's API convention (session['user_id'], see reviews/listings):
  not logged in / suspended -> 401 (empty body)
  logged in but not admin   -> 403 (JSON error)
All SQL is parameterized (DoD: no string-built queries).
"""
from functools import wraps

from flask import jsonify, session

from app.db import get_db
from . import admin_bp
from .utils import (
    serialize_report,
    serialize_user,
    REPORT_STATUS_PENDING,
    REPORT_STATUS_RESOLVED,
    LISTING_STATUS_REMOVED,
    ACCOUNT_STATUS_ACTIVE,
    ACCOUNT_STATUS_SUSPENDED,
    ADMIN_PROTECTED_MESSAGE,
)

REPORT_ALREADY_RESOLVED = 'Report has already been resolved.'


# ---------------------------------------------------------------------------
# Auth guard
# ---------------------------------------------------------------------------

def _load_active_user(db):
    """Return (id, is_admin, account_status) for the session user, or None.

    A suspended account is treated as not-current, so a user suspended
    mid-session is blocked on their next admin request (US-08 AC6).
    """
    uid = session.get('user_id')
    if uid is None:
        return None
    user = db.execute(
        'SELECT id, is_admin, account_status FROM users WHERE id = ?', (uid,)
    ).fetchone()
    if user is None or user['account_status'] != ACCOUNT_STATUS_ACTIVE:
        return None
    return user


def admin_required(view_func):
    """Allow only authenticated admins.

    401 (empty body) when not logged in or suspended; 403 (JSON) for an
    authenticated non-admin (US-05 AC6 / US-08 AC7).
    """
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        user = _load_active_user(get_db())
        if user is None:
            return '', 401
        if not user['is_admin']:
            return jsonify({'error': 'Admin access required'}), 403
        return view_func(*args, **kwargs)
    return wrapper


# ---------------------------------------------------------------------------
# US-05 — Admin Review Reports
# ---------------------------------------------------------------------------

def _fetch_reports(db):
    rows = db.execute(
        'SELECT rep.id, rep.listing_id, rep.reporter_id, rep.reason, '
        '       rep.description, rep.status, rep.submitted_at, '
        '       l.title AS listing_title, '
        '       u.display_name AS reporter_name '
        'FROM reports rep '
        'JOIN users u ON u.id = rep.reporter_id '
        'LEFT JOIN listings l ON l.id = rep.listing_id '
        'ORDER BY rep.submitted_at DESC, rep.id DESC'
    ).fetchall()
    return [serialize_report(r) for r in rows]


@admin_bp.route('/api/admin/reports', methods=['GET'])
@admin_required
def list_reports():
    """US-05 AC1/AC5: list all reports (empty list when none)."""
    return jsonify({'reports': _fetch_reports(get_db())}), 200


@admin_bp.route('/api/admin/reports/<int:report_id>/remove', methods=['POST'])
@admin_required
def remove_reported_listing(report_id):
    """US-05 AC2/AC3: remove the reported listing and resolve the report."""
    db = get_db()
    # SAST rule below flags any Flask-request value reaching db.execute(),
    # even when it's only ever bound as a `?` parameter (as here) rather than
    # interpolated into the SQL text. See SECURITY_FINDINGS_LOG.md.
    report = db.execute(  # nosemgrep: python_flask_rule-flask-tainted-sql-string
        'SELECT id, listing_id, status FROM reports WHERE id = ?', (report_id,)
    ).fetchone()
    if report is None:
        return jsonify({'error': 'Report not found'}), 404
    if report['status'] != REPORT_STATUS_PENDING:
        # One-way state machine: a resolved report cannot be re-actioned.
        return jsonify({'error': REPORT_ALREADY_RESOLVED}), 409

    db.execute(  # nosemgrep: python_flask_rule-flask-tainted-sql-string
        'UPDATE listings SET status = ? WHERE id = ?',
        (LISTING_STATUS_REMOVED, report['listing_id']),
    )
    db.execute(  # nosemgrep: python_flask_rule-flask-tainted-sql-string
        'UPDATE reports SET status = ? WHERE id = ?',
        (REPORT_STATUS_RESOLVED, report_id),
    )
    db.commit()
    return jsonify({'message': 'Listing removed and report resolved'}), 200


@admin_bp.route('/api/admin/reports/<int:report_id>/dismiss', methods=['POST'])
@admin_required
def dismiss_report(report_id):
    """US-05 AC4: resolve the report, leave the listing visible."""
    db = get_db()
    report = db.execute(  # nosemgrep: python_flask_rule-flask-tainted-sql-string
        'SELECT id, status FROM reports WHERE id = ?', (report_id,)
    ).fetchone()
    if report is None:
        return jsonify({'error': 'Report not found'}), 404
    if report['status'] != REPORT_STATUS_PENDING:
        # One-way state machine: a resolved report cannot be re-actioned.
        return jsonify({'error': REPORT_ALREADY_RESOLVED}), 409

    db.execute(  # nosemgrep: python_flask_rule-flask-tainted-sql-string
        'UPDATE reports SET status = ? WHERE id = ?',
        (REPORT_STATUS_RESOLVED, report_id),
    )
    db.commit()
    return jsonify({'message': 'Report dismissed'}), 200


# ---------------------------------------------------------------------------
# US-36 — Admin oversight of soft-deleted listings (AC5)
# ---------------------------------------------------------------------------

def _fetch_all_listings(db):
    """Return every listing, including soft-deleted ones, newest first.

    Unlike the public GET /api/listings (which hides is_deleted=1 rows), this
    admin view exposes deleted listings so an administrator retains oversight
    of records that have dropped out of the marketplace (US-36 AC5). Every
    original column value is preserved by the soft delete (US-36 AC1).
    """
    rows = db.execute(
        'SELECT id, seller_id, title, description, price, category, condition, '
        '       image, status, is_deleted, created_at, updated_at '
        'FROM listings ORDER BY created_at DESC, id DESC'
    ).fetchall()
    return [
        {
            'id': r['id'],
            'seller_id': r['seller_id'],
            'title': r['title'],
            'description': r['description'],
            'price': r['price'],
            'category': r['category'],
            'condition': r['condition'],
            'image': r['image'],
            'status': r['status'],
            'is_deleted': bool(r['is_deleted']),
            'created_at': r['created_at'],
            'updated_at': r['updated_at'],
        }
        for r in rows
    ]


@admin_bp.route('/api/admin/listings', methods=['GET'])
@admin_required
def list_all_listings():
    """US-36 AC5: list every listing (including soft-deleted) for admin oversight."""
    return jsonify({'listings': _fetch_all_listings(get_db())}), 200


# ---------------------------------------------------------------------------
# US-08 — Admin Suspend User
# ---------------------------------------------------------------------------

def _fetch_users(db):
    rows = db.execute(
        'SELECT id, student_id, display_name, email, is_admin, account_status '
        'FROM users ORDER BY id'
    ).fetchall()
    return [serialize_user(r) for r in rows]


@admin_bp.route('/api/admin/users', methods=['GET'])
@admin_required
def list_users():
    """US-08 AC1: list all users with id, student_id, name, email, status."""
    return jsonify({'users': _fetch_users(get_db())}), 200


@admin_bp.route('/api/admin/users/<int:user_id>/suspend', methods=['POST'])
@admin_required
def suspend_user(user_id):
    """US-08 AC2/AC5: suspend a non-admin user; refuse to suspend an admin (403)."""
    db = get_db()
    target = db.execute(  # nosemgrep: python_flask_rule-flask-tainted-sql-string
        'SELECT id, is_admin FROM users WHERE id = ?', (user_id,)
    ).fetchone()
    if target is None:
        return jsonify({'error': 'User not found'}), 404
    if target['is_admin']:
        return jsonify({'error': ADMIN_PROTECTED_MESSAGE}), 403

    db.execute(  # nosemgrep: python_flask_rule-flask-tainted-sql-string
        'UPDATE users SET account_status = ? WHERE id = ?',
        (ACCOUNT_STATUS_SUSPENDED, user_id),
    )
    db.commit()
    return jsonify({'message': 'User suspended'}), 200


@admin_bp.route('/api/admin/users/<int:user_id>/reinstate', methods=['POST'])
@admin_required
def reinstate_user(user_id):
    """US-08 AC4: reinstate a suspended user."""
    db = get_db()
    target = db.execute(  # nosemgrep: python_flask_rule-flask-tainted-sql-string
        'SELECT id FROM users WHERE id = ?', (user_id,)
    ).fetchone()
    if target is None:
        return jsonify({'error': 'User not found'}), 404

    db.execute(  # nosemgrep: python_flask_rule-flask-tainted-sql-string
        'UPDATE users SET account_status = ? WHERE id = ?',
        (ACCOUNT_STATUS_ACTIVE, user_id),
    )
    db.commit()
    return jsonify({'message': 'User reinstated'}), 200
