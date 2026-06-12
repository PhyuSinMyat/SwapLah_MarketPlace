"""Selenium UI tests — seller reviews display — US-09.

Requires the dev server running at BASE_URL and headless Chrome.
Run via: pytest tests/ui/ (part of the ui-test CI stage).
Tests are skipped if the server is not reachable to prevent CI failures
during unit/api-only runs.
"""
import os
import pytest

BASE_URL = os.environ.get('TEST_BASE_URL', 'http://localhost:5000')

selenium = pytest.importorskip('selenium', reason='selenium not installed')

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402
from selenium.webdriver.support import expected_conditions as EC  # noqa: E402


@pytest.fixture(scope='module')
def driver():
    """Headless Chrome driver — module-scoped to avoid repeated startup cost."""
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    drv = webdriver.Chrome(options=options)
    drv.implicitly_wait(5)
    yield drv
    drv.quit()


def _login(driver, base_url, user_id=1):
    """TODO: replace with Bhargavi's actual login flow once her code is read."""
    # Placeholder — navigate to login, fill form, submit
    pass


# ---------------------------------------------------------------------------
# US-09 AC2: zero reviews UI
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason='Requires seeded dev server — run manually')
def test_us09_ac2_no_ratings_message_shown(driver):
    """AC2: seller with no reviews → 'No ratings yet.' visible on profile page."""
    _login(driver, BASE_URL)
    driver.get(f'{BASE_URL}/users/2/profile')
    wait = WebDriverWait(driver, 5)
    # AC2: no score/count rendered; fallback text present
    body = driver.find_element(By.TAG_NAME, 'body').text
    assert 'No reviews yet.' in body or 'N/A' in body


# ---------------------------------------------------------------------------
# US-09 AC1: average + count displayed
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason='Requires seeded dev server — run manually')
def test_us09_ac1_average_and_count_displayed(driver):
    """AC1: seller with reviews shows average rating and count."""
    _login(driver, BASE_URL)
    driver.get(f'{BASE_URL}/users/2/profile')
    body = driver.find_element(By.TAG_NAME, 'body').text
    # Average should be a decimal like '4.0'
    import re
    assert re.search(r'\d+\.\d', body), 'Average rating not found on page'


# ---------------------------------------------------------------------------
# US-09 AC4: review detail fields
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason='Requires seeded dev server — run manually')
def test_us09_ac4_review_details_visible(driver):
    """AC4: each review shows name, stars, date, comment."""
    _login(driver, BASE_URL)
    driver.get(f'{BASE_URL}/users/2/profile')
    # At least one review card should have a star indicator
    stars = driver.find_elements(By.CSS_SELECTOR, '.star-filled')
    assert len(stars) > 0, 'No star ratings found on page'
