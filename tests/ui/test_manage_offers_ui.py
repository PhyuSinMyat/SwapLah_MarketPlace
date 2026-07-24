"""Selenium UI tests — seller's "Manage Offers" section on the listing detail page.

Covers:
  US-12: view pending offers for a listing
  US-13: accept an offer (auto-rejects competing offers)
  US-22: reject an offer (other offers stay pending)

Offer setup is done through the real APIs (register → listing → offer),
so these tests focus on the seller's management UI itself rather than
re-testing offer submission (see test_offer_submission_ui.py for that).

Skips cleanly (never fails) when Selenium, a browser, or a running dev
server is unavailable. Run for real locally:
    python run.py
    pytest tests/ui/test_manage_offers_ui.py -v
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
        'email': f'ui_manage_{role}_{token}@mymail.nyp.edu.sg',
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


def _create_listing(driver, title):
    resp = _api(driver, 'POST', '/api/listings', {
        'title': title,
        'description': 'Selenium-created listing for the manage-offers UI test',
        'price': 30.0,
        'category': 'Textbooks',
        'condition': 'Good',
        'image': 'ui-test-placeholder.jpg',
    })
    assert resp['status'] == 201, f'listing failed: {resp}'
    return resp['body']['id']


def _submit_price_offer(driver, listing_id, price):
    resp = _api(driver, 'POST', '/api/offers', {
        'listing_id': listing_id,
        'offer_type': 'price',
        'proposed_price': price,
    })
    assert resp['status'] == 201, f'offer failed: {resp}'
    return resp['body']['offer_id']


def _accept_native_confirm(driver):
    """Accept the browser's native confirm() dialog triggered by Accept/Reject."""
    WebDriverWait(driver, 5).until(EC.alert_is_present())
    driver.switch_to.alert.accept()


def _setup_listing_with_two_offers(driver):
    """Seller + listing + two buyers each with a pending price offer.

    Returns (seller, seller_id, listing_id, offer1_id, offer2_id).
    Leaves the browser logged in as the seller, viewing the listing page.
    """
    seller = _register(driver, 'seller')
    buyer1 = _register(driver, 'buyer1')
    buyer2 = _register(driver, 'buyer2')

    seller_id = _login(driver, seller)
    listing_id = _create_listing(driver, 'Manage Offers Test Textbook')

    _login(driver, buyer1)
    offer1_id = _submit_price_offer(driver, listing_id, 20.0)

    _login(driver, buyer2)
    offer2_id = _submit_price_offer(driver, listing_id, 25.0)

    _login(driver, seller)
    driver.get(f'{BASE_URL}/listings/{listing_id}')
    WebDriverWait(driver, 20).until(
        EC.visibility_of_element_located((By.ID, 'manage-offers'))
    )

    return seller, seller_id, listing_id, offer1_id, offer2_id


# ---------------------------------------------------------------------------
# US-12: view pending offers for a listing
# ---------------------------------------------------------------------------

def test_us12_seller_sees_pending_offers_on_listing_page(driver):
    _require_server()
    _reset_session(driver)

    _, _, listing_id, offer1_id, offer2_id = _setup_listing_with_two_offers(driver)

    WebDriverWait(driver, 20).until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, '#offers-list > [data-offer-id]')) == 2
    )
    cards = driver.find_elements(By.CSS_SELECTOR, '#offers-list > [data-offer-id]')
    offer_ids_shown = {card.get_attribute('data-offer-id') for card in cards}
    assert offer_ids_shown == {str(offer1_id), str(offer2_id)}

    body_text = driver.find_element(By.ID, 'offers-list').text
    assert '$20.00' in body_text
    assert '$25.00' in body_text


# ---------------------------------------------------------------------------
# US-13: accept an offer, auto-rejecting competing offers
# ---------------------------------------------------------------------------

def test_us13_seller_accepts_offer_rejects_others(driver):
    _require_server()
    _reset_session(driver)

    _, _, listing_id, offer1_id, offer2_id = _setup_listing_with_two_offers(driver)

    WebDriverWait(driver, 20).until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, '#offers-list > [data-offer-id]')) == 2
    )
    accept_btn = driver.find_element(
        By.CSS_SELECTOR, f'[data-offer-id="{offer1_id}"] [data-action="accept"]'
    )
    accept_btn.click()
    _accept_native_confirm(driver)

    # Both offers disappear from the *pending* view: offer1 is now accepted,
    # offer2 was auto-rejected as a competing offer (US-13 AC3).
    WebDriverWait(driver, 20).until(
        EC.visibility_of_element_located((By.ID, 'offers-empty'))
    )
    assert not driver.find_elements(By.CSS_SELECTOR, '#offers-list > [data-offer-id]')

    # Verify server-side state matches what the UI implies.
    offer1 = _api(driver, 'GET', f'/api/offers/listing/{listing_id}?status=accepted')
    assert any(o['id'] == offer1_id for o in offer1['body']['offers'])
    offer2 = _api(driver, 'GET', f'/api/offers/listing/{listing_id}?status=rejected')
    assert any(o['id'] == offer2_id for o in offer2['body']['offers'])


# ---------------------------------------------------------------------------
# US-22: reject an offer, other offers remain pending
# ---------------------------------------------------------------------------

def test_us22_seller_rejects_offer_others_remain_pending(driver):
    _require_server()
    _reset_session(driver)

    _, _, listing_id, offer1_id, offer2_id = _setup_listing_with_two_offers(driver)

    WebDriverWait(driver, 20).until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, '#offers-list > [data-offer-id]')) == 2
    )
    reject_btn = driver.find_element(
        By.CSS_SELECTOR, f'[data-offer-id="{offer1_id}"] [data-action="reject"]'
    )
    reject_btn.click()
    _accept_native_confirm(driver)

    # offer1 drops out of the pending list; offer2 (untouched) remains.
    WebDriverWait(driver, 20).until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, '#offers-list > [data-offer-id]')) == 1
    )
    remaining = driver.find_elements(By.CSS_SELECTOR, '#offers-list > [data-offer-id]')
    assert remaining[0].get_attribute('data-offer-id') == str(offer2_id)

    rejected = _api(driver, 'GET', f'/api/offers/listing/{listing_id}?status=rejected')
    assert any(o['id'] == offer1_id for o in rejected['body']['offers'])
    pending = _api(driver, 'GET', f'/api/offers/listing/{listing_id}')
    assert any(o['id'] == offer2_id for o in pending['body']['offers'])
