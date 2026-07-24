"""Selenium UI test — report an inappropriate review — US-50.

Wiki test item: a logged-in user opens the report form on another user's
review, selects a reason, describes the problem and submits → success
feedback appears; a second attempt is refused (duplicate).

All data is built through the real APIs (register → listing → offer →
accept → review), so the test needs no seed script and stays independent.

Skips cleanly (never fails) when Selenium, a browser, or a running dev server
is unavailable. Run for real locally:
    python run.py
    pytest tests/ui/test_report_review.py -v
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
        'email': f'ui_us50_{role}_{token}@mymail.nyp.edu.sg',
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


def _reviewed_seller(driver, seller, buyer, comment):
    """listing → offer → accept → review; returns the seller's id.

    Ends with the buyer's review posted about the seller.
    """
    _login(driver, seller)
    listing = _api(driver, 'POST', '/api/listings', {
        'title': 'US-50 Test Speaker',
        'description': 'Selenium-created listing for the report flow',
        'price': 20.0,
        'category': 'Electronics',
        'condition': 'Good',
        'image': 'ui-test-placeholder.jpg',
    })
    assert listing['status'] == 201, f'listing failed: {listing}'

    _login(driver, buyer)
    offer = _api(driver, 'POST', '/api/offers', {
        'listing_id': listing['body']['id'],
        'offer_type': 'price',
        'proposed_price': 16.0,
    })
    assert offer['status'] == 201, f'offer failed: {offer}'

    seller_id = _login(driver, seller)
    accepted = _api(driver, 'PUT',
                    f"/api/offers/{offer['body']['offer_id']}/accept")
    assert accepted['status'] == 200, f'accept failed: {accepted}'

    _login(driver, buyer)
    review = _api(driver, 'POST', '/api/reviews', {
        'transaction_id': accepted['body']['transaction_id'],
        'rating': 1,
        'comment': comment,
    })
    assert review['status'] == 201, f'review failed: {review}'
    return seller_id


# ---------------------------------------------------------------------------
# US-50 (wiki UI item): report flow end-to-end + duplicate refusal
# ---------------------------------------------------------------------------

def test_us50_report_review_flow_and_duplicate_refused(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    comment = f'Total scam, do not trade — UI test {uuid.uuid4().hex[:6]}'
    seller_id = _reviewed_seller(driver, seller, buyer, comment)

    # The reviewed seller opens their own profile: the buyer's harsh review
    # is not theirs, so the report control is available.
    _login(driver, seller)
    driver.get(f'{BASE_URL}/users/{seller_id}/profile')

    driver.find_element(By.CSS_SELECTOR, '.report-toggle').click()
    form = driver.find_element(By.CSS_SELECTOR, '.report-form')
    review_id = form.get_attribute('data-review-id')
    Select(form.find_element(By.CSS_SELECTOR, '.report-reason')
           ).select_by_value('Fake Review')
    form.find_element(By.CSS_SELECTOR, '.report-description').send_keys(
        'This buyer never completed the meetup; the review is fabricated.')
    form.find_element(By.CSS_SELECTOR, 'button[type="submit"]').click()

    # Success feedback replaces the form (AC1).
    WebDriverWait(driver, WAIT_SECONDS).until(
        lambda d: 'd-none' not in d.find_element(
            By.CSS_SELECTOR, '.report-success').get_attribute('class')
    )
    success = driver.find_element(By.CSS_SELECTOR, '.report-success')
    assert 'Report submitted' in success.text

    # The review itself is still visible on the page (AC5).
    assert comment in driver.find_element(By.TAG_NAME, 'body').text

    # A duplicate report of the same review is refused with 409 (AC4).
    dup = _api(driver, 'POST', f'/api/reviews/{review_id}/report',
               {'reason': 'Spam', 'description': 'reporting it again'})
    assert dup['status'] == 409, f'duplicate should be refused: {dup}'
    assert 'already reported' in dup['body']['error'].lower()
