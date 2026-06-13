"""Selenium UI tests — seller profile page — US-10.

Skipped unless TEST_BASE_URL points to a running dev server.
All tests require a seeded DB (run seed_dev.py first).
"""
import os
import pytest

BASE_URL = os.environ.get('TEST_BASE_URL', 'http://localhost:5000')

selenium = pytest.importorskip('selenium', reason='selenium not installed')

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402
from selenium.webdriver.support import expected_conditions as EC  # noqa: E402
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
    """TODO: replace with Bhargavi's actual login flow."""
    pass


# ---------------------------------------------------------------------------
# US-10 AC5: unauthenticated redirect
# ---------------------------------------------------------------------------

def test_us10_ac5_unauthenticated_redirects_to_login(driver):
    """AC5: not logged in → redirected to /login page.

    This is the one Selenium test wired to actually run: it needs no login
    flow (it only asserts the unauthenticated redirect). It skips cleanly when
    the browser or dev server is unavailable, so CI without Chrome stays green.
    Run it for real locally with: `python run.py`, then `pytest tests/ui`.
    """
    _require_server()
    driver.delete_all_cookies()
    driver.get(f'{BASE_URL}/users/2/profile')
    assert 'login' in driver.current_url.lower()


# ---------------------------------------------------------------------------
# US-10 AC1: page loads with seller info
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason='Requires seeded dev server — run manually')
def test_us10_ac1_profile_page_loads(driver):
    """AC1: authenticated → page 200 with Display Name, avg, count, reviews."""
    _login(driver)
    driver.get(f'{BASE_URL}/users/2/profile')
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert 'Seller' in body  # display name
    # Average or 'N/A'
    assert any(x in body for x in ['N/A', '.'])


# ---------------------------------------------------------------------------
# US-10 AC2: average displayed as exactly 1 dp
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason='Requires seeded dev server — run manually')
def test_us10_ac2_average_one_decimal_place(driver):
    """AC2: average displayed to exactly 1 dp (e.g. '4.0', not '4')."""
    _login(driver)
    driver.get(f'{BASE_URL}/users/2/profile')
    import re
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert re.search(r'\b\d\.\d\b', body), '1dp average not found'


# ---------------------------------------------------------------------------
# US-10 AC3: no reviews fallback text
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason='Requires seeded dev server — run manually')
def test_us10_ac3_no_reviews_fallback(driver):
    """AC3: seller with no reviews → 'No reviews yet.' and 'N/A'."""
    _login(driver)
    driver.get(f'{BASE_URL}/users/3/profile')  # seed user 3 with no reviews
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert 'No reviews yet.' in body
    assert 'N/A' in body


# ---------------------------------------------------------------------------
# US-20: Sort dropdown + rating filter visible
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason='Requires seeded dev server — run manually')
def test_us20_sort_and_filter_controls_present(driver):
    """US-20: sort dropdown and rating filter exist on profile page."""
    _login(driver)
    driver.get(f'{BASE_URL}/users/2/profile')
    sort_select = driver.find_elements(By.CSS_SELECTOR, 'select[name="sort"]')
    rating_select = driver.find_elements(By.CSS_SELECTOR, 'select[name="rating"]')
    assert sort_select, 'Sort dropdown not found'
    assert rating_select, 'Rating filter not found'
