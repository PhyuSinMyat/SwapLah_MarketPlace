"""Unit tests — audit-log helpers (app/admin/utils.py, US-35).

serialize_admin_action is pure. record_admin_action needs only a DB-API
connection, so it is exercised against a bare in-memory sqlite3 rather than
a Flask app context.
"""
import sqlite3

import pytest

from app.admin.utils import (
    record_admin_action,
    serialize_admin_action,
    ACTION_LABELS,
    ACTION_REMOVE_LISTING,
    ACTION_DISMISS_REPORT,
    ACTION_SUSPEND_USER,
    ACTION_REINSTATE_USER,
    ACTION_RESTORE_LISTING,
    TARGET_TYPE_LISTING,
    TARGET_TYPE_USER,
    NO_ADMIN_ACTIONS,
)


@pytest.fixture()
def db():
    """Bare sqlite3 connection holding just the admin_actions table."""
    conn = sqlite3.connect(':memory:')
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE admin_actions (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            admin_id     INTEGER NOT NULL,
            action_type  TEXT    NOT NULL,
            target_type  TEXT    NOT NULL,
            target_id    INTEGER NOT NULL,
            target_label TEXT    NOT NULL,
            performed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    yield conn
    conn.close()


def test_record_admin_action_inserts_one_row_and_returns_id(db):  # pylint: disable=redefined-outer-name
    new_id = record_admin_action(db, 1, ACTION_SUSPEND_USER, TARGET_TYPE_USER,
                                 2, 'Alice Tan')

    rows = db.execute('SELECT * FROM admin_actions').fetchall()
    assert len(rows) == 1
    assert rows[0]['id'] == new_id
    assert rows[0]['admin_id'] == 1
    assert rows[0]['action_type'] == 'SUSPEND_USER'
    assert rows[0]['target_type'] == 'user'
    assert rows[0]['target_id'] == 2
    assert rows[0]['target_label'] == 'Alice Tan'
    assert rows[0]['performed_at'] is not None


def test_record_admin_action_returns_increasing_ids(db):  # pylint: disable=redefined-outer-name
    first = record_admin_action(db, 1, ACTION_SUSPEND_USER, TARGET_TYPE_USER,
                                2, 'Alice')
    second = record_admin_action(db, 1, ACTION_REINSTATE_USER, TARGET_TYPE_USER,
                                 2, 'Alice')
    assert second > first


def test_record_admin_action_does_not_interpolate_the_label(db):  # pylint: disable=redefined-outer-name
    """A quote-heavy label is stored verbatim, proving it is bound not built."""
    nasty = "'; DROP TABLE admin_actions; --"
    record_admin_action(db, 1, ACTION_REMOVE_LISTING, TARGET_TYPE_LISTING,
                        5, nasty)

    rows = db.execute('SELECT target_label FROM admin_actions').fetchall()
    assert len(rows) == 1
    assert rows[0]['target_label'] == nasty


def test_serialize_admin_action_shape_and_label_lookup():
    row = {
        'id': 7, 'admin_id': 1, 'admin_name': 'Admin One',
        'action_type': ACTION_RESTORE_LISTING, 'target_type': 'listing',
        'target_id': 4, 'target_label': 'Physics Textbook',
        'performed_at': '2026-07-24 10:00:00',
    }
    out = serialize_admin_action(row)
    assert out['admin_name'] == 'Admin One'
    assert out['action_label'] == 'Restored listing'
    assert set(out) == {
        'id', 'admin_id', 'admin_name', 'action_type', 'action_label',
        'target_type', 'target_id', 'target_label', 'performed_at',
    }


def test_serialize_admin_action_falls_back_to_raw_action_type():
    """An unknown action_type still renders rather than raising."""
    row = {
        'id': 1, 'admin_id': 1, 'admin_name': 'A', 'action_type': 'MYSTERY',
        'target_type': 'user', 'target_id': 2, 'target_label': 'X',
        'performed_at': '2026-07-24 10:00:00',
    }
    assert serialize_admin_action(row)['action_label'] == 'MYSTERY'


def test_every_action_constant_has_a_human_readable_label():
    for action in (ACTION_REMOVE_LISTING, ACTION_DISMISS_REPORT,
                   ACTION_SUSPEND_USER, ACTION_REINSTATE_USER,
                   ACTION_RESTORE_LISTING):
        assert ACTION_LABELS[action]
        assert ACTION_LABELS[action] != action


def test_empty_state_message_is_exact():
    assert NO_ADMIN_ACTIONS == 'No admin actions recorded.'
