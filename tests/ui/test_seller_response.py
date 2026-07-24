"""Selenium UI test — seller responds to a review — US-39.

Wiki test item: the reviewed seller posts a response from their own profile
page → the response appears directly beneath the review. All data is built
through the real APIs (register → listing → offer → accept → review), so the
test needs no seed script and stays independent of other UI tests.

Skips cleanly (never fails) when Selenium, a browser, or a running dev server
is unavailable. Run for real locally:
    python run.py
    pytest tests/ui/test_seller_response.py -v
"""
import os
import uuid
import pytest

BASE_URL = os.environ.get('TEST_BASE_URL', 'http://localhost:5000')

selenium = pytest.importorskip('selenium', reason='selenium not installed')

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402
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
        'email': f'ui_response_{role}_{token}@mymail.nyp.edu.sg',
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


def _reviewed_transaction(driver, seller, buyer, comment):
    """Drive listing → offer → accept → review through the real APIs.

    Ends with the buyer's review posted about the seller; returns seller_id.
    """
    seller_id = _login(driver, seller)
    listing = _api(driver, 'POST', '/api/listings', {
        'title': 'UI Test Camera',
        'description': 'Selenium-created listing for the response flow',
        'price': 30.0,
        'category': 'Electronics',
        'condition': 'Good',
        'image': 'ui-test-placeholder.jpg',
    })
    assert listing['status'] == 201, f'listing failed: {listing}'

    _login(driver, buyer)
    offer = _api(driver, 'POST', '/api/offers', {
        'listing_id': listing['body']['id'],
        'offer_type': 'price',
        'proposed_price': 25.0,
    })
    assert offer['status'] == 201, f'offer failed: {offer}'

    _login(driver, seller)
    accepted = _api(driver, 'PUT',
                    f"/api/offers/{offer['body']['offer_id']}/accept")
    assert accepted['status'] == 200, f'accept failed: {accepted}'

    _login(driver, buyer)
    review = _api(driver, 'POST', '/api/reviews', {
        'transaction_id': accepted['body']['transaction_id'],
        'rating': 3,
        'comment': comment,
    })
    assert review['status'] == 201, f'review failed: {review}'
    return seller_id


# ---------------------------------------------------------------------------
# US-39 (wiki UI item): seller posts a response → shown beneath the review
# ---------------------------------------------------------------------------

def test_us39_seller_response_appears_beneath_review(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    review_comment = f'Decent camera — UI test {uuid.uuid4().hex[:6]}'
    seller_id = _reviewed_transaction(driver, seller, buyer, review_comment)

    # The reviewed seller opens their own profile and sees the respond form.
    _login(driver, seller)
    driver.get(f'{BASE_URL}/users/{seller_id}/profile')
    form = driver.find_element(By.CSS_SELECTOR, '.respond-form')

    response_text = f'Thanks for the honest feedback! {uuid.uuid4().hex[:6]}'
    form.find_element(By.CSS_SELECTOR, '.response-input').send_keys(response_text)
    form.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()

    # On 201 the page reloads and renders the response beneath the review.
    WebDriverWait(driver, WAIT_SECONDS).until(
        lambda d: d.find_elements(By.CSS_SELECTOR, '.review-response')
    )
    block = driver.find_element(By.CSS_SELECTOR, '.review-response')
    assert response_text in block.text
    assert seller['display_name'] in block.text     # "Response from <seller>"

    body = driver.find_element(By.TAG_NAME, 'body').text
    assert body.index(review_comment) < body.index(response_text), \
        'response must appear beneath its parent review'

    # The one-time form is gone now that the response exists (AC3 in the UI).
    assert not driver.find_elements(By.CSS_SELECTOR, '.respond-form')
