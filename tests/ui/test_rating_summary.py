"""Selenium UI tests — seller profile rating summary — US-49.

Wiki test items:
  1. Summary at the top of the profile shows the 1-dp average and count
     (AC1–AC4) and updates after a new review is submitted (AC6).
  2. Empty state: "N/A" with a count of 0 (AC5).

All data is built through the real APIs (register → listing → offer →
accept → review), so the tests need no seed script and stay independent.

Skips cleanly (never fails) when Selenium, a browser, or a running dev server
is unavailable. Run for real locally:
    python run.py
    pytest tests/ui/test_rating_summary.py -v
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
        'email': f'ui_us49_{role}_{token}@mymail.nyp.edu.sg',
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


def _completed_transactions(driver, seller, buyer, count):
    """listing → offer → accept, *count* times; returns transaction ids.

    Leaves the browser logged in as the buyer.
    """
    _login(driver, seller)
    listing_ids = []
    for i in range(count):
        listing = _api(driver, 'POST', '/api/listings', {
            'title': f'US-49 Test Item {i + 1}',
            'description': 'Selenium-created listing for the summary tests',
            'price': 10.0,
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

    _login(driver, seller)
    transaction_ids = []
    for offer_id in offer_ids:
        accepted = _api(driver, 'PUT', f'/api/offers/{offer_id}/accept')
        assert accepted['status'] == 200, f'accept failed: {accepted}'
        transaction_ids.append(accepted['body']['transaction_id'])

    _login(driver, buyer)
    return transaction_ids


def _summary_card_text(driver, seller_id):
    driver.get(f'{BASE_URL}/users/{seller_id}/profile')
    return driver.find_element(By.CSS_SELECTOR, 'main .card').text


# ---------------------------------------------------------------------------
# Wiki UI item 1 / AC1–AC4 + AC6: values shown and live-updating
# ---------------------------------------------------------------------------

def test_us49_summary_shows_average_count_and_updates(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    txns = _completed_transactions(driver, seller, buyer, 4)
    seller_id = _login(driver, seller)
    _login(driver, buyer)

    # Three 4★ reviews → average 4.0, count 3 (AC1/AC2-style values, 1 dp).
    for txn in txns[:3]:
        review = _api(driver, 'POST', '/api/reviews',
                      {'transaction_id': txn, 'rating': 4})
        assert review['status'] == 201, f'review failed: {review}'

    summary = _summary_card_text(driver, seller_id)
    assert '4.0' in summary
    assert '/ 5.0' in summary
    assert '3 reviews' in summary
    assert '4.00' not in summary                   # AC4: one decimal place

    # AC6: a new 5★ review → reload shows count 4 and average 4.3 (17/4).
    review = _api(driver, 'POST', '/api/reviews',
                  {'transaction_id': txns[3], 'rating': 5})
    assert review['status'] == 201, f'review failed: {review}'

    summary = _summary_card_text(driver, seller_id)
    assert '4.3' in summary
    assert '4 reviews' in summary


# ---------------------------------------------------------------------------
# Wiki UI item 2 / AC5: empty state — N/A with a count of 0
# ---------------------------------------------------------------------------

def test_us49_empty_state_na_and_zero(driver):
    _require_server()
    _reset_session(driver)

    fresh_seller = _register(driver, 'fresh')
    viewer = _register(driver, 'viewer')
    fresh_seller_id = _login(driver, fresh_seller)
    _login(driver, viewer)

    summary = _summary_card_text(driver, fresh_seller_id)
    assert 'N/A' in summary
    assert '0 reviews' in summary
