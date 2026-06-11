"""Pytest fixtures for deterministic API and Selenium test runs."""

import os
import shutil
import socket
import sqlite3
import threading
from pathlib import Path
from wsgiref.simple_server import make_server

import pytest

ROOT = Path(__file__).resolve().parent

from app import create_app
from app.auth.routes import _active_tokens
from app.database import hash_password, init_db

TEST_EMAIL = "alice@student.nyp.edu.sg"
TEST_PASSWORD = "Password1!"
TEST_STUDENT_ID = "S1000001A"


def pytest_collection_modifyitems(config, items):
    """Record whether this pytest run collected Selenium UI tests."""
    config._swaplah_needs_live_server = any(  # pylint: disable=protected-access
        "tests/ui" in str(item.fspath).replace("\\", "/") for item in items
    )


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _seed_user(conn):
    existing = conn.execute(
        "SELECT id FROM users WHERE lower(email) = ?",
        (TEST_EMAIL.lower(),),
    ).fetchone()
    if existing:
        return

    conn.execute(
        "INSERT INTO users "
        "(student_id, email, display_name, contact_number, password_hash) "
        "VALUES (?, ?, ?, ?, ?)",
        (
            TEST_STUDENT_ID,
            TEST_EMAIL,
            "Alice",
            "91234567",
            hash_password(TEST_PASSWORD),
        ),
    )
    conn.commit()


@pytest.fixture(scope="session", autouse=True)
def live_server(request):
    """Start a real Flask server only for Selenium UI tests."""
    needs_live_server = getattr(
        request.config, "_swaplah_needs_live_server", False
    )
    if not needs_live_server:
        yield
        return

    _active_tokens.clear()
    port = _find_free_port()
    tmp_root = ROOT / ".tmp"
    tmp_root.mkdir(exist_ok=True)
    tmp_dir = tmp_root / f"ui_{os.getpid()}_{port}"
    tmp_dir.mkdir()
    db_path = tmp_dir / "swaplah_ui_test.db"

    os.environ["SWAPLAH_DATABASE"] = str(db_path)

    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    init_db(conn)
    _seed_user(conn)
    conn.close()

    app = create_app({"TESTING": True, "SECRET_KEY": "test-secret"})
    server = make_server("127.0.0.1", port, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    os.environ["SELENIUM_BASE_URL"] = f"http://127.0.0.1:{port}"

    try:
        yield
    finally:
        server.shutdown()
        thread.join(timeout=5)
        _active_tokens.clear()
        os.environ.pop("SELENIUM_BASE_URL", None)
        os.environ.pop("SWAPLAH_DATABASE", None)
        shutil.rmtree(tmp_dir, ignore_errors=True)
