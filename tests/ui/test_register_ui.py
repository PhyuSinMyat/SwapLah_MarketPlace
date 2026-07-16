"""Selenium UI tests — registration page — US-01.

Skips cleanly (never fails) when Selenium, a browser, or a running dev server
is unavailable, matching the pattern in tests/ui/test_sort_filter_reviews.py.
Each test registers its own throwaway user (unique email per run) so these
tests do not depend on seed_dev.py or on each other.

Run for real locally:
    python run.py
    pytest tests/ui/test_register_ui.py -v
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


def _unique_student():
    """A fresh set of registration details so re-running tests never 409s."""
    token = uuid.uuid4().hex[:10]
    return {
        'student_id': f'S{token[:9].upper()}',
        'first_name': 'Test',
        'last_name': 'Student',
        'display_name': f'Tester{token[:6]}',
        'email': f'ui_{token}@mymail.nyp.edu.sg',
        'contact_number': '91234567',
        'password': 'SecurePass1',
    }


def _fill_register_form(driver, data):
    driver.get(f'{BASE_URL}/register')
    for field in ('student_id', 'first_name', 'last_name', 'display_name',
                  'email', 'contact_number', 'password'):
        el = driver.find_element(By.ID, field)
        el.clear()
        el.send_keys(data[field])
    driver.find_element(By.ID, 'confirm_password').send_keys(data['password'])


# ---------------------------------------------------------------------------
# US-01 AC: registration form is reachable and has every required field
# ---------------------------------------------------------------------------

def test_register_page_loads_with_all_fields(driver):
    _require_server()
    driver.get(f'{BASE_URL}/register')
    for field in ('student_id', 'first_name', 'last_name', 'display_name',
                  'email', 'contact_number', 'password', 'confirm_password'):
        assert driver.find_elements(By.ID, field), f'Missing field: {field}'


# ---------------------------------------------------------------------------
# US-01 AC: a valid, unique submission creates the account and redirects to login
# ---------------------------------------------------------------------------

def test_register_valid_submission_redirects_to_login(driver):
    _require_server()
    data = _unique_student()
    _fill_register_form(driver, data)
    driver.find_element(By.ID, 'register-submit').click()

    WebDriverWait(driver, WAIT_SECONDS).until(EC.url_contains('/login'))
    body = driver.find_element(By.TAG_NAME, 'body').text.lower()
    assert 'created' in body or 'log in' in body


# ---------------------------------------------------------------------------
# US-01 AC: duplicate email is rejected with an on-page error, not a crash
# ---------------------------------------------------------------------------

def test_register_duplicate_email_shows_error(driver):
    _require_server()
    data = _unique_student()
    _fill_register_form(driver, data)
    driver.find_element(By.ID, 'register-submit').click()
    WebDriverWait(driver, WAIT_SECONDS).until(EC.url_contains('/login'))

    second = _unique_student()
    second['email'] = data['email']  # same email, different everything else
    _fill_register_form(driver, second)
    driver.find_element(By.ID, 'register-submit').click()

    error = WebDriverWait(driver, WAIT_SECONDS).until(
        EC.visibility_of_element_located((By.ID, 'register-error'))
    )
    assert '/register' in driver.current_url, 'duplicate email must not redirect away'
    assert 'already' in error.text.lower() or 'exists' in error.text.lower()


# ---------------------------------------------------------------------------
# US-01 AC: mismatched passwords are caught client-side before hitting the API
# ---------------------------------------------------------------------------

def test_register_password_mismatch_shows_error(driver):
    _require_server()
    data = _unique_student()
    driver.get(f'{BASE_URL}/register')
    for field in ('student_id', 'first_name', 'last_name', 'display_name',
                  'email', 'contact_number'):
        driver.find_element(By.ID, field).send_keys(data[field])
    driver.find_element(By.ID, 'password').send_keys('SecurePass1')
    driver.find_element(By.ID, 'confirm_password').send_keys('DifferentPass1')
    driver.find_element(By.ID, 'register-submit').click()

    error = driver.find_element(By.ID, 'register-error')
    assert error.is_displayed()
    assert 'match' in error.text.lower()
    assert '/register' in driver.current_url
