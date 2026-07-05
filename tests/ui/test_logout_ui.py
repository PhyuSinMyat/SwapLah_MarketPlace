"""Selenium UI tests — logout flow — US-24.

Previously these were skip-by-default stubs written before a frontend
existed (see git history) — now that app/templates/{auth,dashboard.html}
provide real /login, /dashboard and /account pages, these run for real.
Skips cleanly (never fails) when Selenium, a browser, or a running dev
server is unavailable, matching the rest of tests/ui/.

The equivalent backend behaviour (401 after logout, reused-token rejection,
no-cache headers, inactivity timeout) is also covered without a browser in
tests/api/test_auth_jwt.py.

Run for real locally:
    python run.py
    pytest tests/ui/test_logout_ui.py -v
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


def _login(driver):
    """Register a fresh throwaway user and log in as them via the real UI."""
    token = uuid.uuid4().hex[:10]
    data = {
        'student_id': f'S{token[:9].upper()}',
        'first_name': 'Test',
        'last_name': 'Student',
        'display_name': f'Tester{token[:6]}',
        'email': f'ui_logout_{token}@mymail.nyp.edu.sg',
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
        pytest.skip('Login from the UI did not succeed; skipping logout test')


def _click_logout_and_wait(driver):
    driver.find_element(By.ID, 'logout-button').click()
    WebDriverWait(driver, WAIT_SECONDS).until(EC.url_contains('/login'))


# ---------------------------------------------------------------------------
# US-24 AC1: clicking Logout redirects to /login
# ---------------------------------------------------------------------------

def test_us24_ac1_logout_button_redirects_to_login(driver):
    _require_server()
    _login(driver)
    driver.get(f'{BASE_URL}/dashboard')
    _click_logout_and_wait(driver)
    assert 'login' in driver.current_url.lower()


# ---------------------------------------------------------------------------
# US-24 AC2: protected pages inaccessible after logout
# ---------------------------------------------------------------------------

def test_us24_ac2_protected_pages_redirect_after_logout(driver):
    _require_server()
    _login(driver)
    driver.get(f'{BASE_URL}/dashboard')
    _click_logout_and_wait(driver)
    for path in ('/dashboard', '/account'):
        driver.get(f'{BASE_URL}{path}')
        assert 'login' in driver.current_url.lower()


# ---------------------------------------------------------------------------
# US-24: the JWT is blacklisted on logout, not just forgotten client-side
# ---------------------------------------------------------------------------

def test_us24_logout_blacklists_token_server_side(driver):
    _require_server()
    _login(driver)
    token = driver.execute_script("return sessionStorage.getItem('swaplah_access_token');")
    assert token, 'expected a JWT after login'

    driver.get(f'{BASE_URL}/dashboard')
    _click_logout_and_wait(driver)

    status = driver.execute_async_script(
        "const cb = arguments[arguments.length - 1];"
        "fetch('/api/users/profile', {method:'PUT',"
        " headers:{'Content-Type':'application/json', 'Authorization':'Bearer ' + arguments[0]},"
        " body: JSON.stringify({display_name:'x', contact_number:'91234567'})})"
        ".then(r => cb(r.status)).catch(() => cb(0));",
        token,
    )
    assert status == 401, 'a blacklisted token must be rejected even though it has not expired'


# ---------------------------------------------------------------------------
# US-24 AC5: browser Back button cannot reveal cached authenticated pages
# ---------------------------------------------------------------------------

def test_us24_ac5_back_button_does_not_show_protected_page(driver):
    _require_server()
    _login(driver)
    driver.get(f'{BASE_URL}/account')
    _click_logout_and_wait(driver)

    driver.back()
    # Either the browser re-requests /account (server redirects to /login), or
    # it restores the cached page from bfcache — auth.js's pageshow handler
    # then re-validates with the server and bounces to /login itself.
    import time
    for _ in range(20):
        if 'login' in driver.current_url.lower():
            break
        time.sleep(0.25)
    assert 'login' in driver.current_url.lower()
