"""
conftest.py — project-level pytest fixtures for US-01 and US-04.
Merge with any existing conftest.py entries.
"""

import pytest
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service as ChromeService
from app import create_app, db
from app.models.user import User


# ---------------------------------------------------------------------------
# App + DB
# ---------------------------------------------------------------------------

@pytest.fixture()
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-secret-key",
        "WTF_CSRF_ENABLED": False,
    })
    with application.app_context():
        db.create_all()
        yield application
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture(scope="session")
def driver():
    try:
        options = webdriver.ChromeOptions()
        options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        service = ChromeService(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
    except Exception as exc:
        pytest.skip(f"Selenium WebDriver unavailable: {exc}")

    yield driver
    driver.quit()


# ---------------------------------------------------------------------------
# Seed users
# ---------------------------------------------------------------------------

@pytest.fixture()
def seed_user(app):
    """Primary test user — used by auth_headers."""
    u = User(
        student_id     = "S1234567A",
        first_name     = "Alex",
        last_name      = "Tan",
        display_name   = "AlexNYP",
        email          = "alex@mymail.nyp.edu.sg",
        contact_number = "91234567",
        role           = "student",
        status         = "active",
    )
    u.set_password("SecurePass1")
    db.session.add(u)
    db.session.commit()
    return u


@pytest.fixture()
def other_user(app):
    """Secondary user — used to test AC5 (cross-user access)."""
    u = User(
        student_id     = "S9999999Z",
        first_name     = "Bob",
        last_name      = "Lee",
        display_name   = "BobNYP",
        email          = "bob@mymail.nyp.edu.sg",
        contact_number = "81234567",
        role           = "student",
        status         = "active",
    )
    u.set_password("AnotherPass1")
    db.session.add(u)
    db.session.commit()
    return u


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------

@pytest.fixture()
def auth_headers(client, seed_user):
    """Inject a valid session for seed_user."""
    with client.session_transaction() as sess:
        sess["user_id"] = seed_user.id
    return {}


@pytest.fixture()
def other_auth_headers(client, other_user):
    with client.session_transaction() as sess:
        sess["user_id"] = other_user.id
    return {}
