"""Lightweight SQLite database helper for SwapLah.

Uses Python's built-in sqlite3 module so no third-party ORM is required.

For testing, call set_test_connection(conn) with a pre-initialised
in-memory connection before each test, and clear_test_connection()
after, so all routes share the exact same connection object.
"""

import hashlib
import sqlite3
import threading

_test_conn = None
_lock = threading.Lock()


def set_test_connection(conn):
    global _test_conn
    _test_conn = conn


def clear_test_connection():
    global _test_conn
    _test_conn = None


def get_db():
    """Return the active SQLite connection."""
    if _test_conn is not None:
        return _test_conn
    conn = sqlite3.connect("swaplah.db", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn=None):
    """Create all tables."""
    c = conn if conn is not None else get_db()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id      TEXT    UNIQUE NOT NULL,
            email           TEXT    UNIQUE NOT NULL,
            display_name    TEXT    NOT NULL,
            contact_number  TEXT,
            password_hash   TEXT    NOT NULL
        );
    """)
    c.commit()


def hash_password(password):
    """Return SHA-256 hex digest of password."""
    return hashlib.sha256(password.encode()).hexdigest()