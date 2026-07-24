"""Selenium UI tests — pending reviews page — US-40.

Wiki test items:
  1. Unreviewed completed transactions are listed and link through to the
     US-29 review form for the right transaction (reviewed ones excluded)
  2. Empty state "You're all caught up — no reviews pending." for a user
     with nothing awaiting review

All data is built through the real APIs (register → listings → offers →
accept → reviews), so the tests need no seed script and stay independent.

Skips cleanly (never fails) when Selenium, a browser, or a running dev server
is unavailable. Run for real locally:
    python run.py
    pytest tests/ui/test_pending_reviews.py -v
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
        'email': f'ui_pending_{role}_{token}@mymail.nyp.edu.sg',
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


def _completed_transaction(driver, seller, buyer, title):
    """Drive listing → offer → accept; returns the transaction id.

    Leaves the browser logged in as the buyer.
    """
    _login(driver, seller)
    listing = _api(driver, 'POST', '/api/listings', {
        'title': title,
        'description': 'Selenium-created listing for the pending-reviews test',
        'price': 18.0,
        'category': 'Textbooks',
        'condition': 'Good',
        'image': 'ui-test-placeholder.jpg',
    })
    assert listing['status'] == 201, f'listing failed: {listing}'

    _login(driver, buyer)
    offer = _api(driver, 'POST', '/api/offers', {
        'listing_id': listing['body']['id'],
        'offer_type': 'price',
        'proposed_price': 15.0,
    })
    assert offer['status'] == 201, f'offer failed: {offer}'

    _login(driver, seller)
    accepted = _api(driver, 'PUT',
                    f"/api/offers/{offer['body']['offer_id']}/accept")
    assert accepted['status'] == 200, f'accept failed: {accepted}'

    _login(driver, buyer)
    return accepted['body']['transaction_id']


# ---------------------------------------------------------------------------
# Wiki UI item 1 / AC1+AC2+AC4: list, exclusion, and link-through
# ---------------------------------------------------------------------------

def test_us40_pending_listed_and_links_to_review_form(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    tag = uuid.uuid4().hex[:6]
    pending_title = f'Pending Physics Notes {tag}'
    reviewed_title = f'Reviewed Math Notes {tag}'
    pending_txn = _completed_transaction(driver, seller, buyer, pending_title)
    reviewed_txn = _completed_transaction(driver, seller, buyer, reviewed_title)

    # Review one of the two transactions via the API (still the buyer).
    review = _api(driver, 'POST', '/api/reviews',
                  {'transaction_id': reviewed_txn, 'rating': 5})
    assert review['status'] == 201, f'review failed: {review}'

    # AC1 + AC2: only the unreviewed transaction is listed.
    driver.get(f'{BASE_URL}/reviews/pending')
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert pending_title in body
    assert reviewed_title not in body
    assert seller['display_name'] in body       # the other party's name

    # AC4: selecting the entry opens the US-29 form for THAT transaction.
    driver.find_element(
        By.CSS_SELECTOR, f'[data-transaction-id="{pending_txn}"]'
    ).click()
    assert f'/transactions/{pending_txn}/review' in driver.current_url
    form = driver.find_element(By.ID, 'review-form')
    assert form.get_attribute('data-transaction-id') == str(pending_txn)


# ---------------------------------------------------------------------------
# Wiki UI item 2 / AC3: empty state
# ---------------------------------------------------------------------------

def test_us40_empty_state_all_caught_up(driver):
    _require_server()
    _reset_session(driver)

    fresh = _register(driver, 'fresh')
    _login(driver, fresh)

    driver.get(f'{BASE_URL}/reviews/pending')
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert "You're all caught up — no reviews pending." in body
    assert not driver.find_elements(By.CSS_SELECTOR, '[data-transaction-id]'), \
        'no list may be shown in the empty state'
