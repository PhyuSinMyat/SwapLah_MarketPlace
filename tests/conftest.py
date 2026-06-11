import os
import socket
import sqlite3
import threading
from pathlib import Path
from wsgiref.simple_server import make_server

import pytest

from app import create_app
from app.database import hash_password, init_db

ROOT = Path(__file__).resolve().parents[1]


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture(scope="session", autouse=True)
def live_server():
    """Start a single live server for Selenium UI tests."""
    port = _find_free_port()
    db_path = ROOT / "swaplah_ui_test.db"

    if db_path.exists():
        db_path.unlink()

    os.environ["SWAPLAH_DATABASE"] = str(db_path)

    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    init_db(conn)
    conn.execute(
        "INSERT INTO users (student_id, email, display_name, contact_number, password_hash) "
        "VALUES (?, ?, ?, ?, ?)",
        (
            (
            "S1000001A",
            "alex@mymail.nyp.edu.sg",
            "AlexNYP",
            "91234567",
            hash_password("SecurePass1"),
),
        ),
    )
    conn.commit()
    conn.close()

    app = create_app({"TESTING": True, "SECRET_KEY": "test-secret"})
    server = make_server("127.0.0.1", port, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    os.environ["SELENIUM_BASE_URL"] = f"http://127.0.0.1:{port}"
    yield

    server.shutdown()
    thread.join(timeout=5)
    if db_path.exists():
        db_path.unlink()
