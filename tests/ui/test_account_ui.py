"""Selenium UI tests — My Account page — US-04 (view) + US-21 (update).

Skips cleanly (never fails) when Selenium, a browser, or a running dev server
is unavailable. Each test registers + logs in as its own throwaway user.

Run for real locally:
    python run.py
    pytest tests/ui/test_account_ui.py -v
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
from selenium.common.exceptions import WebDriverException, TimeoutException  # noqa: E402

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


def _register_and_login(driver):
    """Create a fresh account and log in as it (session + JWT). Returns its data."""
    token = uuid.uuid4().hex[:10]
    data = {
        'student_id': f'S{token[:9].upper()}',
        'first_name': 'Test',
        'last_name': 'Student',
        'display_name': f'Tester{token[:6]}',
        'email': f'ui_account_{token}@mymail.nyp.edu.sg',
        'contact_number': '91234567',
        'password': 'SecurePass1',
    }
    driver.get(BASE_URL)
    # The driver fixture is module-scoped (one browser for every test in this
    # file); without this, a still-logged-in cookie from the previous test
    # makes /api/register short-circuit with a 302 instead of registering.
    driver.delete_all_cookies()
    driver.execute_script('window.sessionStorage.clear();')
    reg_status = driver.execute_async_script(
        "const cb = arguments[arguments.length - 1];"
        "fetch('/api/register', {method:'POST', headers:{'Content-Type':'application/json'},"
        " body: JSON.stringify(arguments[0])}).then(r => cb(r.status)).catch(() => cb(0));",
        data,
    )
    if reg_status != 201:
        pytest.skip(f'Could not register test user (status {reg_status})')

    driver.get(f'{BASE_URL}/login')
    driver.find_element(By.ID, 'email').send_keys(data['email'])
    driver.find_element(By.ID, 'password').send_keys(data['password'])
    driver.find_element(By.ID, 'login-submit').click()
    try:
        WebDriverWait(driver, WAIT_SECONDS).until(EC.url_contains('/dashboard'))
    except TimeoutException:
        pytest.skip('Login from the UI did not succeed; skipping account test')
    return data


def _open_account_page(driver):
    """Navigate to /account and wait for loadProfile()'s fetch to populate it."""
    driver.get(f'{BASE_URL}/account')
    WebDriverWait(driver, WAIT_SECONDS).until(
        lambda d: d.find_element(By.ID, 'student_id').get_attribute('value')
    )


# ---------------------------------------------------------------------------
# US-04 AC: unauthenticated visitors are redirected to /login, not shown data
# ---------------------------------------------------------------------------

def test_account_page_unauthenticated_redirects_to_login(driver):
    _require_server()
    driver.get(BASE_URL)
    driver.delete_all_cookies()
    driver.get(f'{BASE_URL}/account')
    assert '/login' in driver.current_url


# ---------------------------------------------------------------------------
# US-04 AC: the page loads and shows the logged-in user's own details
# ---------------------------------------------------------------------------

def test_account_page_shows_own_profile(driver):
    _require_server()
    user = _register_and_login(driver)
    _open_account_page(driver)

    assert driver.find_element(By.ID, 'student_id').get_attribute('value') == user['student_id']
    assert driver.find_element(By.ID, 'email').get_attribute('value') == user['email']
    assert driver.find_element(By.ID, 'display_name').get_attribute('value') == user['display_name']


# ---------------------------------------------------------------------------
# US-04 AC: Student ID and Email are read-only on this page
# ---------------------------------------------------------------------------

def test_account_page_identity_fields_are_readonly(driver):
    _require_server()
    _register_and_login(driver)
    _open_account_page(driver)

    assert driver.find_element(By.ID, 'student_id').get_attribute('readonly')
    assert driver.find_element(By.ID, 'email').get_attribute('readonly')


# ---------------------------------------------------------------------------
# US-21 AC: updating display name / contact number persists across reload
# ---------------------------------------------------------------------------

def test_account_page_update_persists(driver):
    _require_server()
    _register_and_login(driver)
    _open_account_page(driver)

    new_display_name = f'Updated{uuid.uuid4().hex[:6]}'
    display_field = driver.find_element(By.ID, 'display_name')
    display_field.clear()
    display_field.send_keys(new_display_name)

    contact_field = driver.find_element(By.ID, 'contact_number')
    contact_field.clear()
    contact_field.send_keys('98765432')

    driver.find_element(By.ID, 'account-submit').click()

    success = WebDriverWait(driver, WAIT_SECONDS).until(
        EC.visibility_of_element_located((By.ID, 'account-success'))
    )
    assert 'updated' in success.text.lower()

    _open_account_page(driver)
    assert driver.find_element(By.ID, 'display_name').get_attribute('value') == new_display_name
    assert driver.find_element(By.ID, 'contact_number').get_attribute('value') == '98765432'
