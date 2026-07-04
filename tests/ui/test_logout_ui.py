"""Selenium UI tests — logout flow — US-24.

SwapLah currently has no server-rendered login page or frontend (it's a
JSON REST API only — see app/auth/routes.py). There is nothing for Selenium
to click yet, so every test below is skipped by default with a clear reason,
following the same pattern as tests/ui/test_seller_profile.py. The bodies
are written against the URLs/behaviour described in US-24 so they can be
un-skipped once a real login/dashboard frontend exists.

The equivalent backend behaviour (401 after logout, reused-token rejection,
no-cache headers, inactivity timeout) is already covered without a browser
in tests/api/test_auth_jwt.py.
"""
import os
import pytest

BASE_URL = os.environ.get('TEST_BASE_URL', 'http://localhost:5000')

selenium = pytest.importorskip('selenium', reason='selenium not installed')

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.common.exceptions import WebDriverException  # noqa: E402


@pytest.fixture(scope='module')
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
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
    """No login page exists yet — placeholder for when a frontend is added."""
    pass


# ---------------------------------------------------------------------------
# US-24 AC1: clicking Logout redirects to /login
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason='No login/dashboard frontend implemented yet — JSON API only')
def test_us24_ac1_logout_button_redirects_to_login(driver):
    _require_server()
    _login(driver)
    driver.get(f'{BASE_URL}/dashboard')
    driver.find_element(By.ID, 'logout-button').click()
    assert 'login' in driver.current_url.lower()


# ---------------------------------------------------------------------------
# US-24 AC2: protected pages inaccessible after logout
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason='No login/dashboard frontend implemented yet — JSON API only')
def test_us24_ac2_protected_pages_redirect_after_logout(driver):
    _require_server()
    _login(driver)
    driver.find_element(By.ID, 'logout-button').click()
    for path in ('/dashboard', '/listings', '/profile', '/offers'):
        driver.get(f'{BASE_URL}{path}')
        assert 'login' in driver.current_url.lower()


# ---------------------------------------------------------------------------
# US-24 AC5: browser Back button cannot reveal cached authenticated pages
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason='No login/dashboard frontend implemented yet — JSON API only')
def test_us24_ac5_back_button_does_not_show_protected_page(driver):
    _require_server()
    _login(driver)
    driver.get(f'{BASE_URL}/dashboard')
    driver.find_element(By.ID, 'logout-button').click()
    driver.back()
    assert 'login' in driver.current_url.lower()
