"""Lightweight SQLite database helper for SwapLah.

Uses Python's built-in sqlite3 module so no third-party ORM is required.

For testing, call set_test_connection(conn) with a pre-initialised
in-memory connection before each test, and clear_test_connection()
after, so all routes share the exact same connection object.
"""

import hashlib
import os
import sqlite3
import threading

from flask import current_app, has_app_context

_test_conn = None
_lock = threading.Lock()


def set_test_connection(conn):
    global _test_conn
    _test_conn = conn


def clear_test_connection():
    global _test_conn
    _test_conn = None


def _get_db_path() -> str:
    """Return the configured SQLite database path."""
    path = os.environ.get("SWAPLAH_DATABASE")
    if path:
        return path
    if has_app_context():
        return current_app.config.get("DATABASE", "swaplah.db")
    return "swaplah.db"


def get_db():
    """Return the active SQLite connection."""
    if _test_conn is not None:
        return _test_conn
    db_path = _get_db_path()
    conn = sqlite3.connect(db_path, check_same_thread=False)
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

        -- LISTINGS TABLE (for offers and transactions integration)
        CREATE TABLE IF NOT EXISTS listings (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            seller_id       INTEGER NOT NULL,
            title           TEXT NOT NULL,
            description     TEXT,
            price           TEXT,
            category        TEXT,
            condition       TEXT CHECK(condition IN ('New', 'Like New', 'Good', 'Fair')),
            image_url       TEXT,
            listing_date    TEXT NOT NULL DEFAULT (date('now')),
            updated_at      TEXT NOT NULL DEFAULT (datetime('now')),
            is_deleted      INTEGER DEFAULT 0,
            FOREIGN KEY (seller_id) REFERENCES users(id)
        );

        -- OFFERS TABLE
        CREATE TABLE IF NOT EXISTS offers (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id      INTEGER NOT NULL,
            buyer_id        INTEGER NOT NULL,
            offer_type      TEXT NOT NULL CHECK(offer_type IN ('price', 'swap')),
            price_offer     REAL,
            swap_listing_id INTEGER,
            status          TEXT NOT NULL DEFAULT 'pending'
                            CHECK(status IN ('pending', 'accepted', 'rejected')),
            created_at      TEXT NOT NULL DEFAULT (datetime('now')),
            updated_at      TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (listing_id) REFERENCES listings(id),
            FOREIGN KEY (buyer_id) REFERENCES users(id),
            FOREIGN KEY (swap_listing_id) REFERENCES listings(id)
        );

        -- TRANSACTIONS TABLE
        CREATE TABLE IF NOT EXISTS transactions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            offer_id        INTEGER NOT NULL UNIQUE,
            listing_id      INTEGER NOT NULL,
            seller_id       INTEGER NOT NULL,
            buyer_id        INTEGER NOT NULL,
            transaction_type TEXT NOT NULL CHECK(transaction_type IN ('sale', 'swap')),
            amount          REAL,
            status          TEXT NOT NULL DEFAULT 'completed'
                            CHECK(status IN ('completed', 'cancelled')),
            created_at      TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (offer_id) REFERENCES offers(id),
            FOREIGN KEY (listing_id) REFERENCES listings(id),
            FOREIGN KEY (seller_id) REFERENCES users(id),
            FOREIGN KEY (buyer_id) REFERENCES users(id)
        );

        -- INDEXES FOR PERFORMANCE
        CREATE INDEX IF NOT EXISTS idx_offers_listing ON offers(listing_id);
        CREATE INDEX IF NOT EXISTS idx_offers_buyer ON offers(buyer_id);
        CREATE INDEX IF NOT EXISTS idx_offers_status ON offers(status);
        CREATE INDEX IF NOT EXISTS idx_transactions_seller ON transactions(seller_id);
        CREATE INDEX IF NOT EXISTS idx_transactions_buyer ON transactions(buyer_id);
    """)
    c.commit()


def hash_password(password):
    """Return SHA-256 hex digest of password."""
    return hashlib.sha256(password.encode()).hexdigest()