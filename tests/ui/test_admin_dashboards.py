"""Selenium UI stubs — Admin dashboards — US-05 / US-08.

The admin epic ships as REST endpoints (/api/admin/...) consumed by the admin
frontend. These stubs document the user-facing flows and are skipped until the
admin UI page + a seeded dev server are available (mirrors the reviews UI tests).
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


@pytest.mark.skip(reason='Requires admin UI page + seeded dev server — run manually')
def test_us05_ac1_reports_dashboard_lists_reports(driver):
    """US-05 AC1: the admin reports view shows reported listings."""
    driver.get(f'{BASE_URL}/admin/reports')
    assert 'report' in driver.find_element(By.TAG_NAME, 'body').text.lower()


@pytest.mark.skip(reason='Requires admin UI page + seeded dev server — run manually')
def test_us08_ac1_users_dashboard_lists_users(driver):
    """US-08 AC1: the admin users view lists accounts with their status."""
    driver.get(f'{BASE_URL}/admin/users')
    assert 'user' in driver.find_element(By.TAG_NAME, 'body').text.lower()
