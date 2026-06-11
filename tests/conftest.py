# tests/conftest.py
import pytest
from app import create_app                  # adjust to your factory
from app.database import get_db, hash_password

TEST_EMAIL = "alice@student.nyp.edu.sg"
TEST_PASSWORD = "Password1!"
TEST_STUDENT_ID = "240001A"

@pytest.fixture
def app():
    app = create_app(testing=True)          # or your test-config path
    with app.app_context():
        _seed_test_user()
        yield app

def _seed_test_user():
    conn = get_db()
    if conn.execute(
        "SELECT id FROM users WHERE lower(email) = ?",
        (TEST_EMAIL.lower(),),
    ).fetchone():
        return
    conn.execute(
        "INSERT INTO users "
        "(student_id, email, display_name, contact_number, password_hash) "
        "VALUES (?, ?, ?, ?, ?)",
        (TEST_STUDENT_ID, TEST_EMAIL, "Alice Tan", "91234567",
         hash_password(TEST_PASSWORD)),
    )
    conn.commit()