"""Selenium UI tests — GET /transactions/<id>, the transaction detail page.

Covers:
  US-42 AC1/AC2: a completed price transaction's full detail is shown
  US-42 AC4: a completed swap transaction shows both listings involved
  US-42 AC5: a non-participant sees a "not found" error, not the details
  US-42 AC9: an unauthenticated visitor is redirected to /login

Skips cleanly (never fails) when Selenium, a browser, or a running dev
server is unavailable. Run for real locally:
    python run.py
    pytest tests/ui/test_transaction_detail_ui.py -v
"""
import os
import uuid
import pytest

BASE_URL = os.environ.get('TEST_BASE_URL', 'http://localhost:5000')

selenium = pytest.importorskip('selenium', reason='selenium not installed')

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402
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
    """Guarantee a logged-out browser before registering fresh test users."""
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
        'email': f'ui_txndetail_{role}_{token}@mymail.nyp.edu.sg',
        'contact_number': '91234567',
        'password': 'SecurePass1',
    }
    resp = _api(driver, 'POST', '/api/register', creds)
    assert resp['status'] == 201, f'register failed: {resp}'
    return creds


def _login(driver, creds):
    resp = _api(driver, 'POST', '/api/login',
                {'email': creds['email'], 'password': creds['password']})
    assert resp['status'] == 200, f'login failed: {resp}'
    return resp['body']['user_id']


def _create_listing(driver, title):
    resp = _api(driver, 'POST', '/api/listings', {
        'title': title,
        'description': f'{title} — Selenium-created listing for the detail-page test',
        'price': 50.0,
        'category': 'Electronics',
        'condition': 'Good',
        'image': 'ui-test-placeholder.jpg',
    })
    assert resp['status'] == 201, f'listing failed: {resp}'
    return resp['body']['id']


def _completed_price_transaction(driver, seller, buyer, listing_title, price=45.0):
    _login(driver, seller)
    listing_id = _create_listing(driver, listing_title)

    _login(driver, buyer)
    offer = _api(driver, 'POST', '/api/offers', {
        'listing_id': listing_id,
        'offer_type': 'price',
        'proposed_price': price,
    })
    assert offer['status'] == 201, f'offer failed: {offer}'
    offer_id = offer['body']['offer_id']

    _login(driver, seller)
    accepted = _api(driver, 'PUT', f'/api/offers/{offer_id}/accept')
    assert accepted['status'] == 200, f'accept failed: {accepted}'

    return accepted['body']['transaction_id']


def _completed_swap_transaction(driver, seller, buyer, target_title, swap_title):
    _login(driver, seller)
    target_id = _create_listing(driver, target_title)

    _login(driver, buyer)
    swap_id = _create_listing(driver, swap_title)
    offer = _api(driver, 'POST', '/api/offers', {
        'listing_id': target_id,
        'offer_type': 'swap',
        'swap_listing_id': swap_id,
    })
    assert offer['status'] == 201, f'offer failed: {offer}'
    offer_id = offer['body']['offer_id']

    _login(driver, seller)
    accepted = _api(driver, 'PUT', f'/api/offers/{offer_id}/accept')
    assert accepted['status'] == 200, f'accept failed: {accepted}'

    return accepted['body']['transaction_id']


# ---------------------------------------------------------------------------
# US-42 AC1/AC2: price transaction full detail displayed
# ---------------------------------------------------------------------------

def test_us42_ac1_ac2_price_transaction_detail_displayed(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    txn_id = _completed_price_transaction(
        driver, seller, buyer, 'Detail Page Price Item', price=45.0
    )

    _login(driver, buyer)
    driver.get(f'{BASE_URL}/transactions/{txn_id}')

    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, 'detail-wrap'))
    )
    body_text = driver.find_element(By.ID, 'detail-wrap').text
    assert 'Detail Page Price Item' in body_text
    assert 'Price Offer' in body_text
    assert '$45.00' in body_text
    assert buyer['display_name'] in body_text
    assert seller['display_name'] in body_text
    assert 'COMPLETED' in body_text


# ---------------------------------------------------------------------------
# US-42 AC4: swap transaction shows both listings involved
# ---------------------------------------------------------------------------

def test_us42_ac4_swap_transaction_detail_displayed(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    txn_id = _completed_swap_transaction(
        driver, seller, buyer, 'Detail Page Swap Target', 'Detail Page Swap Item'
    )

    _login(driver, buyer)
    driver.get(f'{BASE_URL}/transactions/{txn_id}')

    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, 'detail-wrap'))
    )
    body_text = driver.find_element(By.ID, 'detail-wrap').text
    assert 'Detail Page Swap Target' in body_text
    assert 'Detail Page Swap Item' in body_text
    assert 'Swap Offer' in body_text


# ---------------------------------------------------------------------------
# US-42 AC5: non-participant sees a not-found error, not the details
# ---------------------------------------------------------------------------

def test_us42_ac5_unrelated_user_sees_not_found(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    unrelated = _register(driver, 'unrelated')
    txn_id = _completed_price_transaction(
        driver, seller, buyer, 'Detail Page Privacy Item'
    )

    _login(driver, unrelated)
    driver.get(f'{BASE_URL}/transactions/{txn_id}')

    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, 'error'))
    )
    error_text = driver.find_element(By.ID, 'error').text
    assert 'not found' in error_text.lower()
    assert 'Detail Page Privacy Item' not in driver.find_element(By.TAG_NAME, 'body').text


# ---------------------------------------------------------------------------
# US-42 AC9: unauthenticated visitor is redirected to /login
# ---------------------------------------------------------------------------

def test_us42_ac9_unauthenticated_redirects_to_login(driver):
    _require_server()
    _reset_session(driver)

    driver.get(f'{BASE_URL}/transactions/1')

    WebDriverWait(driver, 10).until(EC.url_contains('/login'))
