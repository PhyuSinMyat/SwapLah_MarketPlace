"""Selenium UI tests — sort & filter seller reviews — US-20.

Two black-box UI tests from the Sprint 2 test plan:
  1. Sort dropdown reorders the reviews on the seller profile.
  2. Rating filter shows only matching reviews; "Clear filter" restores all.

Originally these needed pre-seeded dev data (seed_dev.py) and skipped
otherwise; now self-seeding: the test builds its own users, listings, offers
and reviews through the real APIs, so the file runs for real in CI.

Review order note: two reviews created in the same second share a created_at
(1-second resolution) — the profile query tiebreaks on id, so 'newest first'
deterministically shows the later-posted review first.

Skips cleanly (never fails) when Selenium, a browser, or a running dev server
is unavailable. Run for real locally:
    python run.py
    pytest tests/ui/test_sort_filter_reviews.py -v
"""
import os
import uuid
import pytest

BASE_URL = os.environ.get('TEST_BASE_URL', 'http://localhost:5000')

selenium = pytest.importorskip('selenium', reason='selenium not installed')

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import Select, WebDriverWait  # noqa: E402
from selenium.common.exceptions import WebDriverException  # noqa: E402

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


def _api(driver, method, path, payload=None):
    """Same-origin fetch from the loaded page; returns {status, body}."""
    return driver.execute_async_script(
        "const cb = arguments[arguments.length - 1];"
        "fetch(arguments[1], {method: arguments[0],"
        " headers: {'Content-Type': 'application/json'},"
        " body: arguments[2] ? JSON.stringify(arguments[2]) : undefined})"
        ".then(r => r.json()"
        "  .then(j => cb({status: r.status, body: j}))"
        "  .catch(() => cb({status: r.status, body: null})))"
        ".catch(() => cb({status: 0, body: null}));",
        method, path, payload,
    )


def _reset_session(driver):
    """Log out server-side before clearing cookies (anti-flake).

    delete_all_cookies() alone raced under CI's headless Chromium — the old
    session cookie could still ride the next fetch(), so /api/register saw a
    live session (same fix as test_rating_breakdown.py). A real POST
    /api/logout round trip guarantees the session is gone; 401 when not
    logged in is expected and fine.
    """
    driver.get(BASE_URL)
    _api(driver, 'POST', '/api/logout')
    driver.delete_all_cookies()
    driver.get(BASE_URL)


def _register(driver, role):
    """Create a throwaway account via POST /api/register; returns credentials."""
    token = uuid.uuid4().hex[:10]
    creds = {
        'student_id': f'S{token[:9].upper()}',
        'first_name': 'Test',
        'last_name': role.capitalize(),
        'display_name': f'{role.capitalize()}{token[:6]}',
        'email': f'ui_us20_{role}_{token}@mymail.nyp.edu.sg',
        'contact_number': '91234567',
        'password': 'SecurePass1',
    }
    resp = _api(driver, 'POST', '/api/register', creds)
    assert resp['status'] == 201, f'register failed: {resp}'
    return creds


def _login(driver, creds):
    """Log the browser session in as *creds*; returns that user's id."""
    resp = _api(driver, 'POST', '/api/login',
                {'email': creds['email'], 'password': creds['password']})
    assert resp['status'] == 200, f'login failed: {resp}'
    return resp['body']['user_id']


def _seed_two_reviews(driver, tag):
    """Seller with two reviews posted in order: 2★ OLD-…, then 5★ NEW-….

    Returns (seller_id, old_comment, new_comment); browser stays logged in as
    the buyer.
    """
    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    old_comment = f'OLD-{tag} first purchase'
    new_comment = f'NEW-{tag} second purchase'

    _login(driver, seller)
    listing_ids = []
    for i in (1, 2):
        listing = _api(driver, 'POST', '/api/listings', {
            'title': f'US-20 Test Item {i}',
            'description': 'Selenium-created listing for the US-20 tests',
            'price': 14.0,
            'category': 'Textbooks',
            'condition': 'Good',
            'image': 'ui-test-placeholder.jpg',
        })
        assert listing['status'] == 201, f'listing failed: {listing}'
        listing_ids.append(listing['body']['id'])

    _login(driver, buyer)
    offer_ids = []
    for listing_id in listing_ids:
        offer = _api(driver, 'POST', '/api/offers', {
            'listing_id': listing_id,
            'offer_type': 'price',
            'proposed_price': 11.0,
        })
        assert offer['status'] == 201, f'offer failed: {offer}'
        offer_ids.append(offer['body']['offer_id'])

    seller_id = _login(driver, seller)
    transaction_ids = []
    for offer_id in offer_ids:
        accepted = _api(driver, 'PUT', f'/api/offers/{offer_id}/accept')
        assert accepted['status'] == 200, f'accept failed: {accepted}'
        transaction_ids.append(accepted['body']['transaction_id'])

    _login(driver, buyer)
    for transaction_id, rating, comment in (
        (transaction_ids[0], 2, old_comment),      # posted first → oldest
        (transaction_ids[1], 5, new_comment),      # posted second → newest
    ):
        review = _api(driver, 'POST', '/api/reviews',
                      {'transaction_id': transaction_id,
                       'rating': rating, 'comment': comment})
        assert review['status'] == 201, f'review failed: {review}'

    return seller_id, old_comment, new_comment


def _review_cards(driver):
    """Only review cards carry a star row; the summary card does not."""
    return [
        card for card in driver.find_elements(By.CSS_SELECTOR, 'main .card')
        if card.find_elements(By.CSS_SELECTOR, '.star-filled, .star-empty')
    ]


# ---------------------------------------------------------------------------
# US-20: sort dropdown reorders reviews on the profile
# ---------------------------------------------------------------------------

def test_us20_sort_dropdown_reorders_reviews(driver):
    """Switching 'Newest first' -> 'Oldest first' reverses the review order."""
    _require_server()
    _reset_session(driver)

    seller_id, old_comment, new_comment = _seed_two_reviews(
        driver, uuid.uuid4().hex[:6])

    # Default (newest first): the later-posted review appears first.
    driver.get(f'{BASE_URL}/users/{seller_id}/profile')
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert body.index(new_comment) < body.index(old_comment), \
        'newest-first should list the later review first'

    # Switch to oldest first — the select auto-submits on change; wait for
    # the navigation to land before reading the reordered page.
    Select(driver.find_element(By.CSS_SELECTOR, 'select[name="sort"]')
           ).select_by_value('oldest')
    WebDriverWait(driver, WAIT_SECONDS).until(
        lambda d: 'sort=oldest' in d.current_url)
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert body.index(old_comment) < body.index(new_comment), \
        'oldest-first should list the earlier review first'


# ---------------------------------------------------------------------------
# US-20: rating filter shows only matching reviews; clear restores all
# ---------------------------------------------------------------------------

def test_us20_rating_filter_shows_matching_and_clear_restores(driver):
    """Filtering by 5★ hides the 2★ review; 'Clear filter' restores both."""
    _require_server()
    _reset_session(driver)

    seller_id, old_comment, new_comment = _seed_two_reviews(
        driver, uuid.uuid4().hex[:6])

    driver.get(f'{BASE_URL}/users/{seller_id}/profile')
    assert len(_review_cards(driver)) == 2

    # Filter to 5★ — only the 5★ review remains, every card shows 5 filled stars.
    Select(driver.find_element(By.CSS_SELECTOR, 'select[name="rating"]')
           ).select_by_value('5')
    WebDriverWait(driver, WAIT_SECONDS).until(
        lambda d: 'rating=5' in d.current_url)
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert new_comment in body, '5-star review should remain visible'
    assert old_comment not in body, '2-star review should be filtered out'
    cards = _review_cards(driver)
    assert len(cards) == 1
    assert len(cards[0].find_elements(By.CSS_SELECTOR, '.star-filled')) == 5

    # 'Clear filter' restores the full review list.
    driver.find_element(By.LINK_TEXT, 'Clear filter').click()
    WebDriverWait(driver, WAIT_SECONDS).until(
        lambda d: 'rating=5' not in d.current_url)
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert new_comment in body and old_comment in body, \
        'Clear filter should restore all reviews'
    assert len(_review_cards(driver)) == 2
