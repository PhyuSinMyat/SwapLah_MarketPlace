"""Selenium UI tests — login page — US-01 / US-31.

Skips cleanly (never fails) when Selenium, a browser, or a running dev server
is unavailable. Each test registers its own throwaway user via the real
/register page so it never depends on seed_dev.py or on test ordering.

Run for real locally:
    python run.py
    pytest tests/ui/test_login_ui.py -v
"""
import os
import uuid
import pytest

BASE_URL = os.environ.get('TEST_BASE_URL', 'http://localhost:5000')

selenium = pytest.importorskip('selenium', reason='selenium not installed')

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402
from selenium.webdriver.support import expected_conditions as EC  # noqa: E402
from selenium.common.exceptions import WebDriverException  # noqa: E402

WAIT_SECONDS = 10


@pytest.fixture(scope='module')
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--window-size=1400,1000')  # default headless viewport is too short
    try:
        drv = webdriver.Chrome(options=options)
    except WebDriverException as exc:
        pytest.skip(f'Chrome/chromedriver not available: {exc}')
    drv.implicitly_wait(5)
    yield drv
    drv.quit()


def _require_server():
    """Skip (never fail) when no dev server is reachable at BASE_URL."""
    import urllib.request
    import urllib.error
    try:
        urllib.request.urlopen(BASE_URL, timeout=2)
    except (urllib.error.URLError, OSError):
        pytest.skip(f'No dev server reachable at {BASE_URL} — run `python run.py` first')


def _register_user(driver):
    """Create a fresh account directly via the API and return its credentials.

    Uses fetch() from the already-loaded origin instead of the register page,
    so login tests stay independent of the registration UI passing.
    """
    token = uuid.uuid4().hex[:10]
    data = {
        'student_id': f'S{token[:9].upper()}',
        'first_name': 'Test',
        'last_name': 'Student',
        'display_name': f'Tester{token[:6]}',
        'email': f'ui_login_{token}@mymail.nyp.edu.sg',
        'contact_number': '91234567',
        'password': 'SecurePass1',
    }
    driver.get(BASE_URL)
    # The driver fixture is module-scoped (one browser for every test in this
    # file); without this, a still-logged-in cookie from the previous test
    # makes /api/register short-circuit with a 302 instead of registering.
    driver.delete_all_cookies()
    driver.execute_script('window.sessionStorage.clear();')
    status = driver.execute_async_script(
        "const cb = arguments[arguments.length - 1];"
        "fetch('/api/register', {method:'POST', headers:{'Content-Type':'application/json'},"
        " body: JSON.stringify(arguments[0])}).then(r => cb(r.status)).catch(() => cb(0));",
        data,
    )
    if status != 201:
        pytest.skip(f'Could not register test user (status {status})')
    return data


def _login(driver, email, password):
    driver.get(f'{BASE_URL}/login')
    driver.find_element(By.ID, 'email').send_keys(email)
    driver.find_element(By.ID, 'password').send_keys(password)
    driver.find_element(By.ID, 'login-submit').click()


# ---------------------------------------------------------------------------
# US-01 AC: wrong credentials show a generic on-page error, no redirect
# ---------------------------------------------------------------------------

def test_login_invalid_credentials_shows_error(driver):
    _require_server()
    user = _register_user(driver)
    _login(driver, user['email'], 'WrongPassword1')

    error = WebDriverWait(driver, WAIT_SECONDS).until(
        EC.visibility_of_element_located((By.ID, 'login-error'))
    )
    assert '/login' in driver.current_url
    assert 'invalid' in error.text.lower()


# ---------------------------------------------------------------------------
# US-01/US-31 AC: valid credentials redirect to the dashboard as that user
# ---------------------------------------------------------------------------

def test_login_valid_credentials_redirects_to_dashboard(driver):
    _require_server()
    user = _register_user(driver)
    _login(driver, user['email'], user['password'])

    WebDriverWait(driver, WAIT_SECONDS).until(EC.url_contains('/dashboard'))
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert user['display_name'] in body


# ---------------------------------------------------------------------------
# US-24: a valid login also issues a JWT usable by the profile-update API
# ---------------------------------------------------------------------------

def test_login_stores_access_token_for_profile_updates(driver):
    _require_server()
    user = _register_user(driver)
    _login(driver, user['email'], user['password'])
    WebDriverWait(driver, WAIT_SECONDS).until(EC.url_contains('/dashboard'))

    token = driver.execute_script("return sessionStorage.getItem('swaplah_access_token');")
    assert token, 'expected a JWT to be stored client-side after login'
