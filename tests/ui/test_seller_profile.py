"""Selenium UI tests — seller profile page — US-10 (+ US-20 controls).

Originally Sprint-1 placeholders that skipped pending seeded dev data; now
self-seeding: each test builds ALL of its own data through the real APIs
(register → listing → offer → accept → review), so the whole file runs for
real in the ui-test CI stage with no seed script.

Skips cleanly (never fails) when Selenium, a browser, or a running dev server
is unavailable. Run for real locally:
    python run.py
    pytest tests/ui/test_seller_profile.py -v
"""
import os
import re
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
        'email': f'ui_us10_{role}_{token}@mymail.nyp.edu.sg',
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


def _reviewed_seller(driver, seller, buyer, ratings):
    """Create one completed transaction + review per rating; returns seller id.

    Leaves the browser logged in as the buyer (authenticated page viewer).
    """
    _login(driver, seller)
    listing_ids = []
    for i, _ in enumerate(ratings):
        listing = _api(driver, 'POST', '/api/listings', {
            'title': f'US-10 Test Item {i + 1}',
            'description': 'Selenium-created listing for the US-10 tests',
            'price': 12.0,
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
            'proposed_price': 10.0,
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
    for transaction_id, rating in zip(transaction_ids, ratings):
        review = _api(driver, 'POST', '/api/reviews',
                      {'transaction_id': transaction_id, 'rating': rating})
        assert review['status'] == 201, f'review failed: {review}'

    return seller_id


# ---------------------------------------------------------------------------
# US-10 AC5: unauthenticated redirect
# ---------------------------------------------------------------------------

def test_us10_ac5_unauthenticated_redirects_to_login(driver):
    """AC5: not logged in → redirected to /login page."""
    _require_server()
    _reset_session(driver)
    driver.get(f'{BASE_URL}/users/2/profile')
    assert 'login' in driver.current_url.lower()


# ---------------------------------------------------------------------------
# US-10 AC1: page loads with seller info
# ---------------------------------------------------------------------------

def test_us10_ac1_profile_page_loads(driver):
    """AC1: authenticated → page shows Display Name, average, count, reviews."""
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    seller_id = _reviewed_seller(driver, seller, buyer, [4])

    driver.get(f'{BASE_URL}/users/{seller_id}/profile')
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert seller['display_name'] in body, 'seller display name not shown'
    assert '4.0' in body, 'average not shown'
    assert '1 review' in body, 'review count not shown'
    assert driver.find_elements(By.CSS_SELECTOR, '.star-filled'), 'review stars missing'


# ---------------------------------------------------------------------------
# US-10 AC2: average displayed as exactly 1 dp
# ---------------------------------------------------------------------------

def test_us10_ac2_average_one_decimal_place(driver):
    """AC2: ratings 4, 3, 5 → average shown as '4.0' (1 dp, not '4')."""
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    seller_id = _reviewed_seller(driver, seller, buyer, [4, 3, 5])

    driver.get(f'{BASE_URL}/users/{seller_id}/profile')
    summary = driver.find_element(By.CSS_SELECTOR, 'main .card').text
    assert re.search(r'\b4\.0\b', summary), f'1dp average not found in: {summary[:80]}'


# ---------------------------------------------------------------------------
# US-10 AC3: no reviews fallback text
# ---------------------------------------------------------------------------

def test_us10_ac3_no_reviews_fallback(driver):
    """AC3: seller with no reviews → 'No reviews yet.' and 'N/A'."""
    _require_server()
    _reset_session(driver)

    fresh_seller = _register(driver, 'fresh')
    viewer = _register(driver, 'viewer')
    fresh_seller_id = _login(driver, fresh_seller)
    _login(driver, viewer)

    driver.get(f'{BASE_URL}/users/{fresh_seller_id}/profile')
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert 'No reviews yet.' in body
    assert 'N/A' in body


# ---------------------------------------------------------------------------
# US-20: Sort dropdown + rating filter visible
# ---------------------------------------------------------------------------

def test_us20_sort_and_filter_controls_present(driver):
    """US-20: sort dropdown and rating filter exist once the seller has reviews."""
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    seller_id = _reviewed_seller(driver, seller, buyer, [5])

    driver.get(f'{BASE_URL}/users/{seller_id}/profile')
    assert driver.find_elements(By.CSS_SELECTOR, 'select[name="sort"]'), \
        'Sort dropdown not found'
    assert driver.find_elements(By.CSS_SELECTOR, 'select[name="rating"]'), \
        'Rating filter not found'
