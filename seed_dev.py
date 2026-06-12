"""Dev/test data seeder — python seed_dev.py

Seeds the SQLite DB with users, ACCEPTED transactions, and reviews so you can
run the app locally and see real data without waiting for MR !9 to merge.

Safe to run multiple times — uses INSERT OR IGNORE.
DO NOT call this in CI or production.
"""
import sqlite3
import os
from dotenv import load_dotenv

load_dotenv()
DB_PATH = os.environ.get('DATABASE', 'swaplah.db')


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def seed_users(conn):
    users = [
        (1, 'alice@nyp.edu.sg',   'Alice Tan',     'hashed_pw_placeholder'),
        (2, 'bob@nyp.edu.sg',     'Bob Lim',       'hashed_pw_placeholder'),
        (3, 'charlie@nyp.edu.sg', 'Charlie Ng',    'hashed_pw_placeholder'),
        (4, 'diana@nyp.edu.sg',   'Diana Koh',     'hashed_pw_placeholder'),
    ]
    conn.executemany(
        'INSERT OR IGNORE INTO users (id, email, display_name, password_hash) '
        'VALUES (?, ?, ?, ?)',
        users,
    )


def seed_transactions(conn):
    # All ACCEPTED — simulates MR !9 merged state
    transactions = [
        (1, 101, 1, 2, 'ACCEPTED'),  # Alice bought from Bob
        (2, 102, 3, 2, 'ACCEPTED'),  # Charlie bought from Bob
        (3, 103, 1, 4, 'ACCEPTED'),  # Alice bought from Diana
        (4, 104, 2, 3, 'ACCEPTED'),  # Bob bought from Charlie (for US-19 seller-reviews-buyer test)
    ]
    conn.executemany(
        'INSERT OR IGNORE INTO transactions '
        '(id, listing_id, buyer_id, seller_id, status) VALUES (?, ?, ?, ?, ?)',
        transactions,
    )


def seed_reviews(conn):
    # Seed reviews so US-09/US-10 show real data
    reviews = [
        (1, 1, 1, 2, 4, 'Fast shipping, great condition!'),
        (2, 2, 3, 2, 5, None),                            # no comment → 'No comment.'
        (3, 3, 1, 4, 3, 'Item was OK, slight wear.'),
        (4, 4, 2, 3, 5, 'Very honest seller.'),
    ]
    conn.executemany(
        'INSERT OR IGNORE INTO reviews '
        '(id, transaction_id, reviewer_id, reviewee_id, rating, comment) '
        'VALUES (?, ?, ?, ?, ?, ?)',
        reviews,
    )


def _ensure_tables(conn):
    """Create tables if they don't exist (mirrors app/db.py)."""
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY,
            email         TEXT UNIQUE NOT NULL,
            display_name  TEXT NOT NULL,
            password_hash TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id         INTEGER PRIMARY KEY,
            listing_id INTEGER NOT NULL,
            buyer_id   INTEGER NOT NULL,
            seller_id  INTEGER NOT NULL,
            status     TEXT NOT NULL DEFAULT 'PENDING'
        );
        CREATE TABLE IF NOT EXISTS reviews (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            transaction_id INTEGER NOT NULL,
            reviewer_id    INTEGER NOT NULL,
            reviewee_id    INTEGER NOT NULL,
            rating         INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
            comment        TEXT,
            created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(transaction_id, reviewer_id)
        );
    """)


def main():
    conn = get_conn()
    _ensure_tables(conn)
    seed_users(conn)
    seed_transactions(conn)
    seed_reviews(conn)
    conn.commit()
    conn.close()
    print(f'Seeded {DB_PATH} with dev data.')
    print('Users:        Alice(1), Bob(2), Charlie(3), Diana(4)')
    print('Transactions: 1–4 all ACCEPTED')
    print('Reviews:      Bob has avg 4.5 (2 reviews); Diana has 3.0 (1 review)')


if __name__ == '__main__':
    main()
