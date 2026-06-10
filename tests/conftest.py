"""
conftest.py — project-level pytest fixtures for US-01 and US-04.
Merge with any existing conftest.py entries.
"""

import socket
import threading
import time

import pytest
from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service as ChromeService
from sqlalchemy.pool import StaticPool
from werkzeug.serving import make_server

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
def live_server():
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SQLALCHEMY_ENGINE_OPTIONS": {
            "connect_args": {"check_same_thread": False},
            "poolclass": StaticPool,
        },
        "SECRET_KEY": "test-secret-key",
        "WTF_CSRF_ENABLED": False,
    }
    application = create_app(config)
    server = make_server("127.0.0.1", 0, application)
    base_url = f"http://127.0.0.1:{server.server_port}"
    application.base_url = base_url
    thread = threading.Thread(target=server.serve_forever, daemon=True)

    with application.app_context():
        db.create_all()
        if not User.query.filter_by(email="alex@mymail.nyp.edu.sg").first():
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

    thread.start()

    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", server.server_port), timeout=1):
                break
        except OSError:
            time.sleep(0.1)
    else:
        server.shutdown()
        raise RuntimeError(f"Live server failed to start on port {server.server_port}")

    yield application

    server.shutdown()
    server.server_close()
    thread.join(timeout=5)
    with application.app_context():
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture(scope="session")
def base_url(live_server):
    return live_server.base_url


@pytest.fixture(scope="session")
def driver(live_server):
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
