"""Selenium UI tests — GET /transactions, the transaction history page.

Covers:
  US-23 AC3: buyer can see a completed transaction in their history
  US-23 AC4: seller can see the same completed transaction in their history
  US-43 AC1/AC2: transaction status is displayed clearly on the same page
  US-32 AC4: a single user's buyer-side and seller-side deals both appear
             together in their one transaction history view

Skips cleanly (never fails) when Selenium, a browser, or a running dev
server is unavailable. Run for real locally:
    python run.py
    pytest tests/ui/test_transaction_history_ui.py -v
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
        'email': f'ui_txn_{role}_{token}@mymail.nyp.edu.sg',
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
        'description': 'Selenium-created listing for the transaction history test',
        'price': 50.0,
        'category': 'Electronics',
        'condition': 'Good',
        'image': 'ui-test-placeholder.jpg',
    })
    assert resp['status'] == 201, f'listing failed: {resp}'
    return resp['body']['id']


def _completed_transaction(driver, seller, buyer, listing_title):
    """Seller + listing + buyer's accepted price offer. Returns (listing_id, seller_id)."""
    seller_id = _login(driver, seller)
    listing_id = _create_listing(driver, listing_title)

    _login(driver, buyer)
    offer = _api(driver, 'POST', '/api/offers', {
        'listing_id': listing_id,
        'offer_type': 'price',
        'proposed_price': 45.0,
    })
    assert offer['status'] == 201, f'offer failed: {offer}'
    offer_id = offer['body']['offer_id']

    _login(driver, seller)
    accepted = _api(driver, 'PUT', f'/api/offers/{offer_id}/accept')
    assert accepted['status'] == 200, f'accept failed: {accepted}'

    return listing_id, seller_id


# ---------------------------------------------------------------------------
# US-23 AC3: buyer sees the completed transaction
# ---------------------------------------------------------------------------

def test_us23_ac3_buyer_sees_completed_transaction(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    listing_id, _ = _completed_transaction(driver, seller, buyer, 'Buyer History Test Item')

    _login(driver, buyer)
    driver.get(f'{BASE_URL}/transactions')

    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, 'transactions-wrap'))
    )
    row_text = driver.find_element(By.ID, 'transactions-body').text
    assert 'Buyer History Test Item' in row_text
    assert 'buyer' in row_text.lower()
    assert '$45.00' in row_text


# ---------------------------------------------------------------------------
# US-23 AC4: seller sees the same completed transaction
# ---------------------------------------------------------------------------

def test_us23_ac4_seller_sees_completed_transaction(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    listing_id, _ = _completed_transaction(driver, seller, buyer, 'Seller History Test Item')

    _login(driver, seller)
    driver.get(f'{BASE_URL}/transactions')

    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, 'transactions-wrap'))
    )
    row_text = driver.find_element(By.ID, 'transactions-body').text
    assert 'Seller History Test Item' in row_text
    assert 'seller' in row_text.lower()


# ---------------------------------------------------------------------------
# US-43 AC1/AC2: transaction status is displayed clearly on the history page
# ---------------------------------------------------------------------------

def test_us43_ac1_ac2_status_displayed_clearly(driver):
    _require_server()
    _reset_session(driver)

    seller = _register(driver, 'seller')
    buyer = _register(driver, 'buyer')
    _completed_transaction(driver, seller, buyer, 'Status Display Test Item')

    _login(driver, buyer)
    driver.get(f'{BASE_URL}/transactions')

    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, 'transactions-wrap'))
    )
    row_text = driver.find_element(By.ID, 'transactions-body').text
    # Rendered (not raw DOM) text reflects the badge's CSS text-transform,
    # so this confirms the status reads clearly as "COMPLETED" on screen.
    assert 'COMPLETED' in row_text


# ---------------------------------------------------------------------------
# US-32 AC4: one user's buyer- and seller-side deals appear together
# ---------------------------------------------------------------------------

def test_us32_ac4_mixed_buyer_and_seller_roles_shown_together(driver):
    _require_server()
    _reset_session(driver)

    user_a = _register(driver, 'usera')
    user_b = _register(driver, 'userb')

    # Deal 1: user A sells to user B -> user A is the seller.
    _login(driver, user_a)
    listing_1 = _create_listing(driver, 'Mixed Roles Item Sold By A')

    _login(driver, user_b)
    offer_1 = _api(driver, 'POST', '/api/offers', {
        'listing_id': listing_1,
        'offer_type': 'price',
        'proposed_price': 30.0,
    })
    assert offer_1['status'] == 201, f'offer failed: {offer_1}'

    _login(driver, user_a)
    accept_1 = _api(driver, 'PUT', f"/api/offers/{offer_1['body']['offer_id']}/accept")
    assert accept_1['status'] == 200, f'accept failed: {accept_1}'

    # Deal 2: user B sells to user A -> user A is the buyer.
    _login(driver, user_b)
    listing_2 = _create_listing(driver, 'Mixed Roles Item Bought By A')

    _login(driver, user_a)
    offer_2 = _api(driver, 'POST', '/api/offers', {
        'listing_id': listing_2,
        'offer_type': 'price',
        'proposed_price': 20.0,
    })
    assert offer_2['status'] == 201, f'offer failed: {offer_2}'

    _login(driver, user_b)
    accept_2 = _api(driver, 'PUT', f"/api/offers/{offer_2['body']['offer_id']}/accept")
    assert accept_2['status'] == 200, f'accept failed: {accept_2}'

    # View user A's combined history — both deals must appear.
    _login(driver, user_a)
    driver.get(f'{BASE_URL}/transactions')

    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, 'transactions-wrap'))
    )
    row_text = driver.find_element(By.ID, 'transactions-body').text
    assert 'Mixed Roles Item Sold By A' in row_text
    assert 'Mixed Roles Item Bought By A' in row_text
    assert 'seller' in row_text.lower()
    assert 'buyer' in row_text.lower()


def test_transaction_history_empty_state(driver):
    _require_server()
    _reset_session(driver)

    buyer = _register(driver, 'buyer')
    _login(driver, buyer)

    driver.get(f'{BASE_URL}/transactions')

    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, 'empty'))
    )
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert 'no completed transactions' in body.lower()
