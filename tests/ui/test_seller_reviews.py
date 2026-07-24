"""Selenium UI tests — seller reviews display — US-09.

Originally Sprint-1 placeholders that skipped pending seeded dev data; now
self-seeding: each test builds ALL of its own data through the real APIs
(register → listing → offer → accept → review), so the whole file runs for
real in the ui-test CI stage with no seed script.

Skips cleanly (never fails) when Selenium, a browser, or a running dev server
is unavailable. Run for real locally:
    python run.py
    pytest tests/ui/test_seller_reviews.py -v
"""
import os
import uuid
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
        'email': f'ui_us09_{role}_{token}@mymail.nyp.edu.sg',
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


def _reviewed_seller(driver, seller, buyer, reviews):
    """Create one completed transaction + review per (rating, comment) pair.

    Batched by role to minimise session swaps. Returns the seller's id and
    leaves the browser logged in as the buyer (an authenticated page viewer).
    """
    _login(driver, seller)
    listing_ids = []
    for i, _ in enumerate(reviews):
        listing = _api(driver, 'POST', '/api/listings', {
            'title': f'US-09 Test Item {i + 1}',
            'description': 'Selenium-created listing for the US-09 tests',
            'price': 9.0,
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
            'proposed_price': 8.0,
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
    for transaction_id, (rating, comment) in zip(transaction_ids, reviews):
        payload = {'transaction_id': transaction_id, 'rating': rating}
        if comment:
            payload['comment'] = comment
        review = _api(driver, 'POST', '/api/reviews', payload)
        assert review['status'] == 201, f'review failed: {review}'

    return seller_id


# ---------------------------------------------------------------------------
# US-09 AC2: zero reviews UI
# ---------------------------------------------------------------------------

def test_us09_ac2_no_ratings_message_shown(driver):
    """AC2: seller with no reviews → empty-state text visible on profile page."""
    _require_server()
    _reset_session(driver)

    fresh_seller = _register(driver, 'seller')
    viewer = _register(driver, 'viewer')
    fresh_seller_id = _login(driver, fresh_seller)
    _login(driver, viewer)                       # page viewer must be logged in

    driver.get(f'{BASE_URL}/users/{fresh_seller_id}/profile')
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert 'No ratings yet.' in body             # summary card empty state
    assert 'N/A' in body                         # average fallback
    assert 'No reviews yet.' in body             # review-list empty state


# ---------------------------------------------------------------------------
# US-09 AC1: average + count displayed
# ---------------------------------------------------------------------------

def test_us09_ac1_average_and_count_displayed(driver):
    """AC1: seller with ratings 5 and 4 shows average '4.5' and '2 reviews'."""
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    seller_id = _reviewed_seller(driver, seller, buyer,
                                 [(5, 'Great deal'), (4, 'Smooth trade')])

    driver.get(f'{BASE_URL}/users/{seller_id}/profile')
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert '4.5' in body, 'average (4.5) not shown'
    assert '2 reviews' in body, 'review count not shown'


# ---------------------------------------------------------------------------
# US-09 AC4: review detail fields
# ---------------------------------------------------------------------------

def test_us09_ac4_review_details_visible(driver):
    """AC4: a review shows reviewer name, star rating, date and comment."""
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    comment = f'Textbook exactly as described — {uuid.uuid4().hex[:6]}'
    seller_id = _reviewed_seller(driver, seller, buyer, [(4, comment)])

    driver.get(f'{BASE_URL}/users/{seller_id}/profile')
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert buyer['display_name'] in body, 'reviewer display name not shown'
    assert comment in body, 'review comment not shown'

    filled = driver.find_elements(By.CSS_SELECTOR, '.star-filled')
    assert len(filled) == 4, f'expected 4 filled stars, found {len(filled)}'

    # The review card carries its date (created today, rendered as YYYY-MM-DD).
    import re
    assert re.search(r'\d{4}-\d{2}-\d{2}', body), 'review date not shown'
