"""Unit tests for the newly-extracted pure helpers in app/admin/utils.py.

Covers moderation preconditions (report/user/listing state checks), the
empty-state payload builders, the admin-page guard decision, and the
flash-category helper — all extracted from app/admin/{actions,audit,
dashboard,pages,restore,routes}.py.

Pure-function tests — no Flask app context or database needed.
"""

from app.admin.utils import (
    serialize_listing_for_admin,
    check_report_actionable,
    check_user_exists,
    check_user_suspendable,
    check_restorable,
    build_users_list_payload,
    build_audit_log_payload,
    build_dashboard_payload,
    build_removed_listings_payload,
    resolve_admin_page_guard,
    flash_category,
    REPORT_STATUS_PENDING,
    DASHBOARD_EMPTY_MESSAGE,
    NO_REMOVED_LISTINGS,
    NO_ADMIN_ACTIONS,
    NO_USERS_MATCH,
)


LISTING_ROW = {
    'id': 1, 'seller_id': 2, 'title': 'Desk Lamp', 'description': 'LED lamp',
    'price': 20.0, 'category': 'Furniture', 'condition': 'Good', 'image': 'lamp.jpg',
    'status': 'active', 'is_deleted': 1,
    'created_at': '2026-07-01 00:00:00', 'updated_at': '2026-07-02 00:00:00',
}


# ---------------------------------------------------------------------------
# serialize_listing_for_admin — US-36 AC5
# ---------------------------------------------------------------------------

def test_serialize_listing_for_admin_shape():
    payload = serialize_listing_for_admin(LISTING_ROW)
    assert payload['title'] == 'Desk Lamp'
    assert payload['is_deleted'] is True


# ---------------------------------------------------------------------------
# check_report_actionable — US-05/US-45
# ---------------------------------------------------------------------------

def test_report_not_found():
    assert check_report_actionable(None) == 'not_found'


def test_report_already_resolved():
    report = {'status': 'RESOLVED'}
    assert check_report_actionable(report) == 'already_resolved'


def test_report_pending_is_actionable():
    report = {'status': REPORT_STATUS_PENDING}
    assert check_report_actionable(report) is None


# ---------------------------------------------------------------------------
# check_user_exists / check_user_suspendable — US-08/US-48
# ---------------------------------------------------------------------------

def test_user_not_found():
    assert check_user_exists(None) == 'not_found'


def test_user_exists():
    assert check_user_exists({'id': 1}) is None


def test_admin_is_not_suspendable():
    assert check_user_suspendable({'is_admin': 1}) == 'admin_protected'


def test_non_admin_is_suspendable():
    assert check_user_suspendable({'is_admin': 0}) is None


# ---------------------------------------------------------------------------
# check_restorable — US-28
# ---------------------------------------------------------------------------

def test_restore_listing_not_found():
    assert check_restorable(None) == 'not_found'


def test_restore_already_active_listing():
    assert check_restorable({'is_deleted': 0}) == 'already_active'


def test_restore_soft_deleted_listing_is_restorable():
    assert check_restorable({'is_deleted': 1}) is None


# ---------------------------------------------------------------------------
# build_users_list_payload — US-38 AC6
# ---------------------------------------------------------------------------

def test_users_payload_no_message_when_unfiltered_and_empty():
    payload = build_users_list_payload([], filters_applied=False)
    assert payload == {'users': []}


def test_users_payload_message_when_filtered_and_empty():
    payload = build_users_list_payload([], filters_applied=True)
    assert payload == {'users': [], 'message': NO_USERS_MATCH}


def test_users_payload_no_message_when_results_present():
    users = [{'id': 1}]
    payload = build_users_list_payload(users, filters_applied=True)
    assert payload == {'users': users}


# ---------------------------------------------------------------------------
# build_audit_log_payload — US-35 AC5
# ---------------------------------------------------------------------------

def test_audit_log_payload_empty():
    assert build_audit_log_payload([]) == {'audit_log': [], 'message': NO_ADMIN_ACTIONS}


def test_audit_log_payload_non_empty():
    actions = [{'id': 1}]
    assert build_audit_log_payload(actions) == {'audit_log': actions}


# ---------------------------------------------------------------------------
# build_dashboard_payload — US-25 AC3
# ---------------------------------------------------------------------------

def test_dashboard_payload_empty_recent_reports():
    stats = {'active_listings': 5}
    payload = build_dashboard_payload(stats, [])
    assert payload == {'stats': stats, 'recent_reports': [], 'message': DASHBOARD_EMPTY_MESSAGE}


def test_dashboard_payload_with_recent_reports():
    stats = {'active_listings': 5}
    recent = [{'id': 1}]
    payload = build_dashboard_payload(stats, recent)
    assert payload == {'stats': stats, 'recent_reports': recent}


# ---------------------------------------------------------------------------
# build_removed_listings_payload — US-28 AC6
# ---------------------------------------------------------------------------

def test_removed_listings_payload_empty():
    payload = build_removed_listings_payload([])
    assert payload == {'removed_listings': [], 'message': NO_REMOVED_LISTINGS}


def test_removed_listings_payload_non_empty():
    removed = [{'id': 1}]
    assert build_removed_listings_payload(removed) == {'removed_listings': removed}


# ---------------------------------------------------------------------------
# resolve_admin_page_guard — US-45/US-48 AC7
# ---------------------------------------------------------------------------

def test_guard_redirects_when_not_logged_in():
    assert resolve_admin_page_guard(is_logged_in=False, is_active_admin=False) == 'login'


def test_guard_forbids_logged_in_non_admin():
    assert resolve_admin_page_guard(is_logged_in=True, is_active_admin=False) == 'forbidden'


def test_guard_allows_active_admin():
    assert resolve_admin_page_guard(is_logged_in=True, is_active_admin=True) is None


# ---------------------------------------------------------------------------
# flash_category
# ---------------------------------------------------------------------------

def test_flash_category_success():
    assert flash_category(True) == 'success'


def test_flash_category_error():
    assert flash_category(False) == 'error'
