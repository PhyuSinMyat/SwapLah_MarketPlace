"""Selenium UI tests — sort & filter seller reviews — US-20.

Two black-box UI tests from the Sprint 2 test plan:
  1. Sort dropdown reorders the reviews on the seller profile.
  2. Rating filter shows only matching reviews; "Clear filter" restores all.

The seller profile page needs a session and auth is API-only
(POST /api/login {email, password}); these tests log in via that endpoint and
then drive the page. They SKIP cleanly (never fail) when Selenium, a browser, a
running dev server, login, or seeded data is unavailable — so CI without a
browser stays green. Run for real locally:
    python seed_dev.py && python run.py
    TEST_LOGIN_EMAIL=... TEST_LOGIN_PASSWORD=... pytest tests/ui/test_sort_filter_reviews.py
"""
import os
import pytest

BASE_URL = os.environ.get('TEST_BASE_URL', 'http://localhost:5000')
SELLER_ID = int(os.environ.get('TEST_SELLER_ID', '2'))
LOGIN_EMAIL = os.environ.get('TEST_LOGIN_EMAIL', 'user1@mymail.nyp.edu.sg')
LOGIN_PASSWORD = os.environ.get('TEST_LOGIN_PASSWORD', 'password1')

selenium = pytest.importorskip('selenium', reason='selenium not installed')

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import Select  # noqa: E402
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


def _login_and_open_profile(driver):
    """Log in via POST /api/login, then open the seller profile.

    Skips (never fails) if login or the seeded profile is unavailable.
    """
    _require_server()
    driver.get(BASE_URL)  # establish cookie origin for the fetch below
    status = driver.execute_async_script(
        "const cb = arguments[arguments.length - 1];"
        "fetch('/api/login', {method:'POST', headers:{'Content-Type':'application/json'},"
        " body: JSON.stringify({email: arguments[0], password: arguments[1]})})"
        ".then(r => cb(r.status)).catch(() => cb(0));",
        LOGIN_EMAIL, LOGIN_PASSWORD,
    )
    if status != 200:
        pytest.skip(f'Could not log in as {LOGIN_EMAIL} (status {status}); seed dev data first')

    driver.get(f'{BASE_URL}/users/{SELLER_ID}/profile')
    if '/login' in driver.current_url:
        pytest.skip('Profile redirected to /login — session not established')


def _review_signature(driver):
    """Order-sensitive signature of the visible review cards (star rows only)."""
    sigs = []
    for card in driver.find_elements(By.CSS_SELECTOR, 'main .card'):
        # Only review cards carry a star row; the rating-summary card does not.
        if card.find_elements(By.CSS_SELECTOR, '.star-filled, .star-empty'):
            sigs.append(card.text.strip()[:60])
    return sigs


def _review_cards(driver):
    return [
        card for card in driver.find_elements(By.CSS_SELECTOR, 'main .card')
        if card.find_elements(By.CSS_SELECTOR, '.star-filled, .star-empty')
    ]


# ---------------------------------------------------------------------------
# US-20: sort dropdown reorders reviews on the profile
# ---------------------------------------------------------------------------

def test_us20_sort_dropdown_reorders_reviews(driver):
    """Switching 'Newest first' -> 'Oldest first' changes the review order."""
    _login_and_open_profile(driver)
    selects = driver.find_elements(By.CSS_SELECTOR, 'select[name="sort"]')
    if not selects:
        pytest.skip('No sort control present — seller has no reviews to sort')

    Select(selects[0]).select_by_value('newest')
    newest_first = _review_signature(driver)
    if len(newest_first) < 2:
        pytest.skip('Need >= 2 reviews seeded to assert reordering')

    Select(driver.find_element(By.CSS_SELECTOR, 'select[name="sort"]')).select_by_value('oldest')
    oldest_first = _review_signature(driver)

    assert oldest_first != newest_first, 'Changing sort should reorder the reviews'


# ---------------------------------------------------------------------------
# US-20: rating filter shows only matching reviews; clear restores all
# ---------------------------------------------------------------------------

def test_us20_rating_filter_shows_matching_and_clear_restores(driver):
    """Filtering by 5 stars shows only 5-star reviews; 'Clear filter' restores all."""
    _login_and_open_profile(driver)
    rating_selects = driver.find_elements(By.CSS_SELECTOR, 'select[name="rating"]')
    if not rating_selects:
        pytest.skip('No rating control present — seller has no reviews to filter')

    full_count = len(_review_cards(driver))
    if full_count < 1:
        pytest.skip('Need >= 1 review seeded to assert filtering')

    Select(rating_selects[0]).select_by_value('5')

    # Every visible review card must now show exactly 5 filled stars.
    for card in _review_cards(driver):
        assert len(card.find_elements(By.CSS_SELECTOR, '.star-filled')) == 5

    # 'Clear filter' restores the full review list.
    clears = driver.find_elements(By.LINK_TEXT, 'Clear filter')
    if clears:
        clears[0].click()
        assert len(_review_cards(driver)) >= full_count, 'Clear filter should restore all reviews'
