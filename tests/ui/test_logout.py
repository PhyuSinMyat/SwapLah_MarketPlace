"""Selenium UI tests for logout (US-25).

Covers:
  TC-LGT-005  Logout button click → redirects browser to /login
  TC-LGT-006  Browser back button after logout → protected page blocked

Skipped automatically when SELENIUM_BASE_URL is not set so the standard
`python -m unittest discover` run does not require ChromeDriver.

To run:
    SELENIUM_BASE_URL=http://localhost:5000 python -m unittest tests/ui/test_logout.py
"""

import os
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.common.exceptions import WebDriverException
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

_SKIP_REASON = (
    "Selenium tests skipped: set SELENIUM_BASE_URL and install selenium to run."
)


def _build_driver():
    """Return a headless Chrome WebDriver."""
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")

    try:
        return webdriver.Chrome(options=options)
    except WebDriverException:
        try:
            from webdriver_manager.chrome import ChromeDriverManager

            return webdriver.Chrome(
                service=Service(ChromeDriverManager().install()),
                options=options,
            )
        except Exception as exc:
            raise WebDriverException(
                "Chrome WebDriver unavailable and webdriver-manager failed to install it"
            ) from exc


def _api_login(base_url: str, email: str, password: str) -> str:
    """Return a Bearer token obtained from the login API (no browser needed)."""
    import urllib.request, json
    body = json.dumps({"email": email, "password": password}).encode()
    req = urllib.request.Request(
        f"{base_url}/api/auth/login",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())["token"]


class TestLogoutUI(unittest.TestCase):
    """Selenium UI tests for the logout flow."""

    @classmethod
    def setUpClass(cls):
        if not SELENIUM_AVAILABLE:
            raise unittest.SkipTest(_SKIP_REASON)

        cls.base_url = os.environ.get("SELENIUM_BASE_URL", "")
        if not cls.base_url:
            raise unittest.SkipTest(_SKIP_REASON)

        try:
            cls.driver = _build_driver()
        except WebDriverException as exc:
            raise unittest.SkipTest(
                f"Selenium tests skipped: ChromeDriver unavailable ({exc.msg})"
            ) from exc
        cls.driver.implicitly_wait(5)

    @classmethod
    def tearDownClass(cls):
        cls.driver.quit()

    def _ui_login(self, email: str, password: str):
        """Authenticate via the browser UI."""
        self.driver.get(f"{self.base_url}/login")
        self.driver.find_element(By.ID, "email").send_keys(email)
        self.driver.find_element(By.ID, "password").send_keys(password)
        self.driver.find_element(By.ID, "login-btn").click()
        WebDriverWait(self.driver, 10).until(
            EC.url_contains("/dashboard")
        )

    def test_tc_lgt_005_logout_button_redirects_to_login(self):
        """TC-LGT-005: Clicking logout button redirects to /login."""
        self._ui_login("alice@student.nyp.edu.sg", "Password1!")

        logout_btn = WebDriverWait(self.driver, 10).until(
            EC.element_to_be_clickable((By.ID, "logout-btn"))
        )
        logout_btn.click()

        WebDriverWait(self.driver, 10).until(EC.url_contains("/login"))
        self.assertIn("/login", self.driver.current_url)

    def test_tc_lgt_006_back_button_after_logout_blocks_protected_page(self):
        """TC-LGT-006: Browser back after logout must not show protected content.

        The server sets Cache-Control: no-store; the browser must re-request
        the resource and be redirected to /login.
        """
        self._ui_login("alice@student.nyp.edu.sg", "Password1!")

        # Visit a protected page so it enters history
        self.driver.get(f"{self.base_url}/profile")
        WebDriverWait(self.driver, 10).until(
            EC.presence_of_element_located((By.ID, "profile-container"))
        )

        # Log out via button
        logout_btn = WebDriverWait(self.driver, 10).until(
            EC.element_to_be_clickable((By.ID, "logout-btn"))
        )
        logout_btn.click()
        WebDriverWait(self.driver, 10).until(EC.url_contains("/login"))

        # Navigate back
        self.driver.back()
        time.sleep(1)

        current_url = self.driver.current_url
        on_login = "/login" in current_url

        profile_visible = False
        try:
            profile_visible = self.driver.find_element(
                By.ID, "profile-container"
            ).is_displayed()
        except Exception:
            pass

        self.assertTrue(
            on_login or not profile_visible,
            "Protected content was visible after pressing back — "
            "Cache-Control: no-store header may be missing.",
        )


if __name__ == "__main__":
    unittest.main()
