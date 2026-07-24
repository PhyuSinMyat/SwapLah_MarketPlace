"""Selenium UI tests — Admin screens — US-45 (reports) / US-48 (users).

These drive a REAL browser and cover the client-side behaviour the fast
Flask-test-client suites cannot: the confirm() dialog actually firing, the
fetch-based in-place row update, and the forced-failure case where the row must
stay unchanged.

They SKIP cleanly (never fail) unless BOTH are available:
  * Chrome + chromedriver, and
  * a dev server at TEST_BASE_URL seeded via `python seed_dev.py` (which
    creates the admin account used below).

Run for real locally:
    python seed_dev.py
    python run.py
    pytest tests/ui/test_admin_screens_ui.py -v

NOTE (honest reporting): in a plain `pytest` run with no dev server these tests
SKIP, so the confirm() dialog firing and the in-place update are NOT verified by
CI. The fast suites verify everything else (markup, gating structure, access
control, forced-failure at the route level). The dialog itself needs the manual
run above.
"""
import os
import pytest

BASE_URL = os.environ.get('TEST_BASE_URL', 'http://localhost:5000')

# Matches seed_dev.py's admin account.
ADMIN_EMAIL = 'admin@mymail.nyp.edu.sg'
ADMIN_PASSWORD = 'Password123'

selenium = pytest.importorskip('selenium', reason='selenium not installed')

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402
from selenium.webdriver.support import expected_conditions as EC  # noqa: E402
from selenium.common.exceptions import (  # noqa: E402
    WebDriverException, NoSuchElementException, TimeoutException,
)

WAIT_SECONDS = 10


@pytest.fixture(scope='module')
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--window-size=1400,1000')
    try:
        drv = webdriver.Chrome(options=options)
    except WebDriverException as exc:
        pytest.skip(f'Chrome/chromedriver not available: {exc}')
    drv.implicitly_wait(3)
    yield drv
    drv.quit()


def _require_server():
    import urllib.request
    import urllib.error
    try:
        urllib.request.urlopen(BASE_URL, timeout=2)
    except (urllib.error.URLError, OSError):
        pytest.skip(f'No dev server reachable at {BASE_URL} — run `python run.py` first')


def _login_admin(driver):
    """Log in as the seeded admin; skip if those credentials are not present."""
    driver.get(f'{BASE_URL}/login')
    driver.delete_all_cookies()
    driver.get(f'{BASE_URL}/login')
    driver.find_element(By.ID, 'email').send_keys(ADMIN_EMAIL)
    driver.find_element(By.ID, 'password').send_keys(ADMIN_PASSWORD)
    driver.find_element(By.ID, 'login-submit').click()
    try:
        WebDriverWait(driver, WAIT_SECONDS).until(EC.url_contains('/dashboard'))
    except TimeoutException:
        pytest.skip('Seeded admin login did not succeed — run `python seed_dev.py`')


def _first_pending_delete(driver):
    """Return the first PENDING report's Delete button, or skip if none exist."""
    driver.get(f'{BASE_URL}/admin/reports')
    try:
        return driver.find_element(
            By.CSS_SELECTOR, '.js-admin-action[data-action="remove"]')
    except NoSuchElementException:
        pytest.skip('No PENDING report on the seeded server to exercise')
        return None


# ---------------------------------------------------------------------------
# US-45 AC5 — the confirmation dialog fires; declining sends NO request
# ---------------------------------------------------------------------------

def test_us45_delete_confirm_cancel_sends_no_request(driver):
    _require_server()
    _login_admin(driver)
    btn = _first_pending_delete(driver)
    row = btn.find_element(By.XPATH, './ancestor::tr')
    status_before = row.find_element(By.CSS_SELECTOR, '.report-status').text

    # Spy on fetch so we can prove no request was dispatched on cancel.
    driver.execute_script(
        "window.__fetchCalls = 0;"
        "const orig = window.fetch;"
        "window.fetch = function() { window.__fetchCalls++; return orig.apply(this, arguments); };"
    )
    btn.click()
    WebDriverWait(driver, WAIT_SECONDS).until(EC.alert_is_present())
    driver.switch_to.alert.dismiss()  # decline

    calls = driver.execute_script("return window.__fetchCalls;")
    assert calls == 0, 'declining the dialog must dispatch no request'
    status_after = row.find_element(By.CSS_SELECTOR, '.report-status').text
    assert status_after == status_before  # row unchanged


# ---------------------------------------------------------------------------
# US-45 AC2 — confirming Delete resolves the report in place
# ---------------------------------------------------------------------------

def test_us45_delete_confirm_updates_row_in_place(driver):
    _require_server()
    _login_admin(driver)
    btn = _first_pending_delete(driver)
    row = btn.find_element(By.XPATH, './ancestor::tr')

    btn.click()
    WebDriverWait(driver, WAIT_SECONDS).until(EC.alert_is_present())
    driver.switch_to.alert.accept()

    WebDriverWait(driver, WAIT_SECONDS).until(
        lambda d: row.find_element(By.CSS_SELECTOR, '.report-status').text == 'RESOLVED'
    )
    # Resolved rows show no action controls (AC4).
    assert not row.find_elements(By.CSS_SELECTOR, '.js-admin-action')


# ---------------------------------------------------------------------------
# Forced failure — the row is left exactly as it was (rule 2)
# ---------------------------------------------------------------------------

def test_us45_delete_failure_leaves_row_unchanged(driver):
    _require_server()
    _login_admin(driver)
    btn = _first_pending_delete(driver)
    row = btn.find_element(By.XPATH, './ancestor::tr')
    status_before = row.find_element(By.CSS_SELECTOR, '.report-status').text

    # Force every POST to fail without touching the server.
    driver.execute_script(
        "window.fetch = function() {"
        "  return Promise.resolve(new Response("
        "    JSON.stringify({error: 'Simulated failure'}),"
        "    {status: 500, headers: {'Content-Type': 'application/json'}}));"
        "};"
    )
    btn.click()
    WebDriverWait(driver, WAIT_SECONDS).until(EC.alert_is_present())
    driver.switch_to.alert.accept()

    # The visible error appears...
    WebDriverWait(driver, WAIT_SECONDS).until(
        EC.visibility_of_element_located((By.ID, 'admin-error')))
    # ...and the row is unchanged — the screen never claimed success.
    status_after = row.find_element(By.CSS_SELECTOR, '.report-status').text
    assert status_after == status_before
    assert row.find_elements(By.CSS_SELECTOR, '.js-admin-action')  # controls still there


# ---------------------------------------------------------------------------
# US-48 — suspend/reinstate flips the status indicator in place
# ---------------------------------------------------------------------------

def test_us48_suspend_updates_status_in_place(driver):
    _require_server()
    _login_admin(driver)
    driver.get(f'{BASE_URL}/admin/users')
    try:
        btn = driver.find_element(
            By.CSS_SELECTOR, '.js-admin-action[data-action="suspend"]')
    except NoSuchElementException:
        pytest.skip('No active non-admin user on the seeded server to suspend')
        return
    row = btn.find_element(By.XPATH, './ancestor::tr')

    btn.click()
    WebDriverWait(driver, WAIT_SECONDS).until(EC.alert_is_present())
    driver.switch_to.alert.accept()

    WebDriverWait(driver, WAIT_SECONDS).until(
        lambda d: row.find_element(By.CSS_SELECTOR, '.user-status').text == 'Suspended'
    )
    # The control now offers the opposite action (AC2).
    assert row.find_element(
        By.CSS_SELECTOR, '.js-admin-action').get_attribute('data-action') == 'reinstate'


# ---------------------------------------------------------------------------
# US-48 AC6 — a suspended account sees the exact message on the login page
# ---------------------------------------------------------------------------

def test_us48_suspended_login_message_displayed(driver):
    """Manual/seeded only: requires a known suspended account on the server.

    Skips unless SUSPENDED_EMAIL / SUSPENDED_PASSWORD env vars point at one, so
    it never fails in an environment that has no such fixture.
    """
    _require_server()
    email = os.environ.get('SUSPENDED_EMAIL')
    password = os.environ.get('SUSPENDED_PASSWORD')
    if not email or not password:
        pytest.skip('Set SUSPENDED_EMAIL/SUSPENDED_PASSWORD to run this check')

    driver.get(f'{BASE_URL}/login')
    driver.delete_all_cookies()
    driver.get(f'{BASE_URL}/login')
    driver.find_element(By.ID, 'email').send_keys(email)
    driver.find_element(By.ID, 'password').send_keys(password)
    driver.find_element(By.ID, 'login-submit').click()

    error = WebDriverWait(driver, WAIT_SECONDS).until(
        EC.visibility_of_element_located((By.ID, 'login-error')))
    assert error.text == (
        'Your account has been suspended. Please contact the administrator.')
    assert '/login' in driver.current_url  # not logged in
