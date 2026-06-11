"""Shared test infrastructure for SwapLah tests."""

import hashlib
import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app
from app.auth.routes import _active_tokens
from app.database import clear_test_connection, init_db, set_test_connection


def _hash(password):
    return hashlib.sha256(password.encode()).hexdigest()


class SwapLahTestCase(unittest.TestCase):
    """Base test case: fresh in-memory DB + Flask test client per test."""

    def setUp(self):
        # Build an in-memory DB and inject it globally
        self._conn = sqlite3.connect(":memory:", check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        init_db(self._conn)
        set_test_connection(self._conn)

        self._app = create_app({"TESTING": True, "SECRET_KEY": "test-secret"})
        self._client = self._app.test_client()
        _active_tokens.clear()

    def tearDown(self):
        _active_tokens.clear()
        clear_test_connection()
        self._conn.close()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def create_user(
        self,
        student_id="S1000001A",
        email="alice@student.nyp.edu.sg",
        display_name="Alice",
        contact_number="91234567",
        password="Password1!",
    ):
        """Insert a user and return their row id."""
        cur = self._conn.execute(
            "INSERT INTO users (student_id, email, display_name, contact_number, "
            "password_hash) VALUES (?, ?, ?, ?, ?)",
            (student_id, email, display_name, contact_number, _hash(password)),
        )
        self._conn.commit()
        return cur.lastrowid

    def login_user(self, email, password):
        """Log in via the API and return the Bearer token."""
        resp = self._client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        self.assertEqual(resp.status_code, 200, resp.get_json())
        return resp.get_json()["token"]

    def auth_headers(self, token):
        return {"Authorization": f"Bearer {token}"}