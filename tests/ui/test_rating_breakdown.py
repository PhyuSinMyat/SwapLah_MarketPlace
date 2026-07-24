"""Selenium UI tests — star-rating distribution breakdown — US-30.

Wiki test items:
  1. Breakdown component renders correct tier counts (known dataset 5,5,4,2)
  2. Empty state 'No ratings yet.' shown for a seller with no reviews

All data is built through the real APIs (register → listings → offers →
accept → reviews), so the tests need no seed script and stay independent.

Skips cleanly (never fails) when Selenium, a browser, or a running dev server
is unavailable. Run for real locally:
    python run.py
    pytest tests/ui/test_rating_breakdown.py -v
"""
import os
import uuid
import pytest

BASE_URL = os.environ.get('TEST_BASE_URL', 'http://localhost:5000')

selenium = pytest.importorskip('selenium', reason='selenium not installed')

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.common.exceptions import WebDriverException  # noqa: E402

RATINGS = (5, 5, 4, 2)                       # US-30 AC2 known dataset
EXPECTED_TIER_COUNTS = {5: '2', 4: '1', 3: '0', 2: '1', 1: '0'}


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


def _reset_session(driver):
    """Guarantee a logged-out browser before registering fresh test users.

    This module's two tests share one Chrome instance (module-scoped driver),
    and the first test leaves the browser logged in as its buyer. Relying on
    driver.delete_all_cookies() alone raced under CI's headless Chromium: a
    dev/CI machine occasionally observed the old session cookie still being
    sent on the very next fetch(), causing /api/register to see
    session['user_id'] still set and short-circuit into its "already logged
    in" 302 branch (see AC1/AC2's `assert resp['status'] == 201` failing with
    a 302 instead). POSTing to /api/logout first clears the session
    server-side and returns an explicit Set-Cookie deletion, which is a real
    HTTP round trip rather than a WebDriver-protocol side channel — so unlike
    delete_all_cookies(), the browser can't still be holding a valid cookie
    once this call returns. 401 (nothing to log out of) is expected and fine.
    """
    driver.get(BASE_URL)
    _api(driver, 'POST', '/api/logout')
    driver.delete_all_cookies()
    driver.get(BASE_URL)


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


def _register(driver, role):
    """Create a throwaway account via POST /api/register; returns credentials."""
    token = uuid.uuid4().hex[:10]
    creds = {
        'student_id': f'S{token[:9].upper()}',
        'first_name': 'Test',
        'last_name': role.capitalize(),
        'display_name': f'{role.capitalize()}{token[:6]}',
        'email': f'ui_breakdown_{role}_{token}@mymail.nyp.edu.sg',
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


def _seed_reviews_via_apis(driver, seller, buyer, ratings):
    """Create one completed transaction + review per rating; returns seller id.

    Batched by role to minimise session swaps: seller lists everything, buyer
    offers on everything, seller accepts everything, buyer reviews everything.
    Leaves the browser logged in as the buyer (authenticated page viewer).
    """
    _login(driver, seller)
    listing_ids = []
    for i, _ in enumerate(ratings):
        listing = _api(driver, 'POST', '/api/listings', {
            'title': f'Breakdown Test Item {i + 1}',
            'description': 'Selenium-created listing for the breakdown test',
            'price': 15.0,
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
    for transaction_id, rating in zip(transaction_ids, ratings):
        review = _api(driver, 'POST', '/api/reviews',
                      {'transaction_id': transaction_id, 'rating': rating})
        assert review['status'] == 201, f'review failed: {review}'

    return seller_id


# ---------------------------------------------------------------------------
# Wiki UI item 1 / AC1+AC2: breakdown renders correct per-tier counts
# ---------------------------------------------------------------------------

def test_us30_breakdown_renders_correct_tier_counts(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    seller_id = _seed_reviews_via_apis(driver, seller, buyer, RATINGS)

    driver.get(f'{BASE_URL}/users/{seller_id}/profile')
    breakdown = driver.find_element(By.CSS_SELECTOR, '.rating-breakdown')
    for star, expected in EXPECTED_TIER_COUNTS.items():
        count = breakdown.find_element(
            By.CSS_SELECTOR, f'[data-star="{star}"] .tier-count'
        ).text.strip()
        assert count == expected, f'{star}-star tier shows {count}, expected {expected}'


# ---------------------------------------------------------------------------
# Wiki UI item 2 / AC3: empty state for a seller with no reviews
# ---------------------------------------------------------------------------

def test_us30_empty_state_no_ratings_yet(driver):
    _require_server()
    _reset_session(driver)

    fresh_seller = _register(driver, 'fresh')
    viewer = _register(driver, 'viewer')

    fresh_seller_id = _login(driver, fresh_seller)
    _login(driver, viewer)                    # page viewer must be logged in

    driver.get(f'{BASE_URL}/users/{fresh_seller_id}/profile')
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert 'No ratings yet.' in body
    assert not driver.find_elements(By.CSS_SELECTOR, '.rating-breakdown'), \
        'breakdown must not render for a seller with zero reviews'
