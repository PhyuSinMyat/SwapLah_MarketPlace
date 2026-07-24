"""Selenium UI tests — Make an Offer modal on the listing detail page.

Covers:
  US-02: submit a price offer
  US-03: submit a swap offer

All data is built through the real APIs (register → listing creation), so
the tests need no seed script and stay independent.

Skips cleanly (never fails) when Selenium, a browser, or a running dev
server is unavailable. Run for real locally:
    python run.py
    pytest tests/ui/test_offer_submission_ui.py -v
"""
import os
import uuid
import pytest

BASE_URL = os.environ.get('TEST_BASE_URL', 'http://localhost:5000')

selenium = pytest.importorskip('selenium', reason='selenium not installed')

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait, Select  # noqa: E402
from selenium.webdriver.support import expected_conditions as EC  # noqa: E402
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


def _reset_session(driver):
    """Guarantee a logged-out browser before registering fresh test users.

    See tests/ui/test_rating_breakdown.py's _reset_session for why this goes
    through a real /api/logout call rather than relying on
    delete_all_cookies() alone.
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
        'email': f'ui_offer_{role}_{token}@mymail.nyp.edu.sg',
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


def _create_listing(driver, title, price=25.0):
    """Create a listing as the currently-logged-in user; returns its id."""
    resp = _api(driver, 'POST', '/api/listings', {
        'title': title,
        'description': 'Selenium-created listing for the offer UI test',
        'price': price,
        'category': 'Textbooks',
        'condition': 'Good',
        'image': 'ui-test-placeholder.jpg',
    })
    assert resp['status'] == 201, f'listing failed: {resp}'
    return resp['body']['id']


# ---------------------------------------------------------------------------
# US-02: submit a price offer
# ---------------------------------------------------------------------------

def test_us02_submit_price_offer_shows_success_message(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')

    _login(driver, seller)
    listing_id = _create_listing(driver, 'Price Offer Test Textbook')

    _login(driver, buyer)
    driver.get(f'{BASE_URL}/listings/{listing_id}')

    WebDriverWait(driver, 20).until(
        EC.visibility_of_element_located((By.ID, 'offer-btn'))
    )
    driver.find_element(By.ID, 'offer-btn').click()

    WebDriverWait(driver, 5).until(
        EC.visibility_of_element_located((By.ID, 'offer-price'))
    )
    price_input = driver.find_element(By.ID, 'offer-price')
    price_input.clear()
    price_input.send_keys('19.50')
    driver.find_element(By.ID, 'offer-submit').click()

    success = WebDriverWait(driver, 20).until(
        EC.visibility_of_element_located((By.ID, 'offer-success'))
    )
    assert 'submitted' in success.text.lower()

    # Verify server-side via the real API too, not just the UI message.
    mine = _api(driver, 'GET', '/api/offers/mine')
    matching = [o for o in mine['body']['offers'] if o['listing_id'] == listing_id]
    assert len(matching) == 1
    assert matching[0]['offer_type'] == 'price'
    assert matching[0]['price_offer'] == 19.5


# ---------------------------------------------------------------------------
# US-03: submit a swap offer
# ---------------------------------------------------------------------------

def test_us03_submit_swap_offer_shows_success_message(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')

    _login(driver, seller)
    target_listing_id = _create_listing(driver, 'Swap Offer Target Item')

    _login(driver, buyer)
    swap_listing_id = _create_listing(driver, 'Buyer Swap Item', price=15.0)

    driver.get(f'{BASE_URL}/listings/{target_listing_id}')

    WebDriverWait(driver, 20).until(
        EC.visibility_of_element_located((By.ID, 'offer-btn'))
    )
    driver.find_element(By.ID, 'offer-btn').click()

    # Bootstrap's .btn-check pattern visually hides the radio input itself
    # (only its <label> is rendered as the clickable button), so a real user
    # — and Selenium — clicks the label, not the input.
    driver.find_element(By.CSS_SELECTOR, 'label[for="offer-type-swap"]').click()

    swap_select_el = driver.find_element(By.ID, 'offer-swap-listing')
    WebDriverWait(driver, 20).until(
        lambda d: len(Select(swap_select_el).options) > 1
    )
    Select(swap_select_el).select_by_value(str(swap_listing_id))

    driver.find_element(By.ID, 'offer-submit').click()

    success = WebDriverWait(driver, 20).until(
        EC.visibility_of_element_located((By.ID, 'offer-success'))
    )
    assert 'submitted' in success.text.lower()

    mine = _api(driver, 'GET', '/api/offers/mine')
    matching = [o for o in mine['body']['offers'] if o['listing_id'] == target_listing_id]
    assert len(matching) == 1
    assert matching[0]['offer_type'] == 'swap'
    assert matching[0]['swap_listing_id'] == swap_listing_id
