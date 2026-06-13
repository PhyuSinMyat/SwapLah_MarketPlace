"""Selenium UI stubs — Reporting flows — US-15 / US-18.

The reporting epic ships as REST endpoints (/api/reports, /api/reports/me)
consumed by the frontend. These stubs document the user-facing flows and are
skipped until the UI page + a seeded dev server are available (mirrors the
reviews/admin UI tests).
"""
import os
import pytest

BASE_URL = os.environ.get('TEST_BASE_URL', 'http://localhost:5000')

selenium = pytest.importorskip('selenium', reason='selenium not installed')

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402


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


@pytest.mark.skip(reason='Requires UI page + seeded dev server — run manually')
def test_us15_report_listing_flow(driver):
    """US-15: a student submits a report from a listing."""
    driver.get(f'{BASE_URL}/listings')
    assert 'SwapLah' in driver.find_element(By.TAG_NAME, 'body').text


@pytest.mark.skip(reason='Requires UI page + seeded dev server — run manually')
def test_us18_my_reports_flow(driver):
    """US-18: a student views their own submitted reports."""
    driver.get(f'{BASE_URL}/my-reports')
    assert 'report' in driver.find_element(By.TAG_NAME, 'body').text.lower()
