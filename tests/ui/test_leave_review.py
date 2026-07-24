"""Selenium UI test — leave-review submission flow — US-29.

Wiki test item: submit the review form → the review appears on the reviewed
user's profile. The test builds ALL of its own data through the real APIs
(register → listing → offer → accept → review form), so it needs no seed
script and stays independent of other UI tests.

Skips cleanly (never fails) when Selenium, a browser, or a running dev server
is unavailable. Run for real locally:
    python run.py
    pytest tests/ui/test_leave_review.py -v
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
        'email': f'ui_review_{role}_{token}@mymail.nyp.edu.sg',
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


def _completed_transaction(driver, seller, buyer):
    """Drive listing → offer → accept through the real APIs.

    Returns (transaction_id, seller_id). Leaves the browser logged in as the
    buyer, ready to open the leave-review page.
    """
    seller_id = _login(driver, seller)
    listing = _api(driver, 'POST', '/api/listings', {
        'title': 'UI Test Textbook',
        'description': 'Selenium-created listing for the review flow',
        'price': 12.0,
        'category': 'Textbooks',
        'condition': 'Good',
        'image': 'ui-test-placeholder.jpg',
    })
    assert listing['status'] == 201, f'listing failed: {listing}'

    _login(driver, buyer)
    offer = _api(driver, 'POST', '/api/offers', {
        'listing_id': listing['body']['id'],
        'offer_type': 'price',
        'proposed_price': 10.0,
    })
    assert offer['status'] == 201, f'offer failed: {offer}'

    _login(driver, seller)
    accepted = _api(driver, 'PUT',
                    f"/api/offers/{offer['body']['offer_id']}/accept")
    assert accepted['status'] == 200, f'accept failed: {accepted}'

    _login(driver, buyer)
    return accepted['body']['transaction_id'], seller_id


# ---------------------------------------------------------------------------
# US-29 (wiki UI item): submit review form → review appears on profile
# ---------------------------------------------------------------------------

def test_us29_submit_form_review_appears_on_profile(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    transaction_id, seller_id = _completed_transaction(driver, seller, buyer)

    # Open the leave-review form as the buyer.
    driver.get(f'{BASE_URL}/transactions/{transaction_id}/review')
    assert driver.find_element(By.ID, 'review-form')

    # Pick 4 stars (click the visible label, the radio itself is hidden),
    # write a comment, submit.
    comment = f'Smooth deal — UI test {uuid.uuid4().hex[:6]}'
    driver.find_element(By.CSS_SELECTOR, 'label[for="star-4"]').click()
    driver.find_element(By.ID, 'comment').send_keys(comment)
    driver.find_element(By.ID, 'submit-review').click()

    # On 201 the page redirects to the reviewee's profile.
    WebDriverWait(driver, WAIT_SECONDS).until(
        lambda d: f'/users/{seller_id}/profile' in d.current_url
    )

    body = driver.find_element(By.TAG_NAME, 'body').text
    assert comment in body, 'submitted review comment not shown on profile'
    assert buyer['display_name'] in body, 'reviewer name not shown on profile'
