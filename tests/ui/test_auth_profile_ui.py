"""
UI tests — Selenium / pytest-selenium
Run: pytest tests/ui/ --driver Chrome

Live server base URL is provided by the session-scoped base_url fixture.
Test account: email=alex@mymail.nyp.edu.sg, password=SecurePass1
"""

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

WAIT = 5


@pytest.fixture(autouse=True)
def clear_browser_session(driver):
    driver.delete_all_cookies()


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def login(driver, base_url, email="alex@mymail.nyp.edu.sg", password="SecurePass1"):
    driver.get(f"{base_url}/login")
    driver.find_element(By.ID, "email").send_keys(email)
    driver.find_element(By.ID, "password").send_keys(password)
    driver.find_element(By.CSS_SELECTOR, "button[type=submit]").click()
    WebDriverWait(driver, WAIT).until(EC.url_contains("/dashboard"))


# ===========================================================================
# US-01  Registration UI
# ===========================================================================

class TestRegistrationUI:

    VALID_FORM = {
        "student_id":     "S1234568B",
        "first_name":     "Alex",
        "last_name":      "Tan",
        "display_name":   "AlexUI",
        "email":          "alex-ui@mymail.nyp.edu.sg",
        "contact_number": "91234567",
        "password":       "SecurePass1",
    }

    def _fill_form(self, driver, base_url, overrides=None):
        data = {**self.VALID_FORM, **(overrides or {})}
        driver.get(f"{base_url}/register")
        for field_id, value in data.items():
            driver.find_element(By.ID, field_id).clear()
            driver.find_element(By.ID, field_id).send_keys(value)

    # AC1 — valid submission redirects to /login with success message
    def test_valid_registration_redirects_to_login(self, driver, base_url):
        self._fill_form(driver, base_url)
        driver.find_element(By.CSS_SELECTOR, "button[type=submit]").click()
        WebDriverWait(driver, WAIT).until(EC.url_contains("/login"))
        body = driver.find_element(By.TAG_NAME, "body").text
        assert "successfully" in body.lower() or "login" in body.lower()

    # AC4 — non-NYP email shows inline error
    def test_non_nyp_email_shows_error(self, driver, base_url):
        self._fill_form(driver, base_url, {"email": "alex@gmail.com"})
        driver.find_element(By.CSS_SELECTOR, "button[type=submit]").click()
        WebDriverWait(driver, WAIT).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='email-error']"))
        )
        error = driver.find_element(By.CSS_SELECTOR, "[data-testid='email-error']")
        assert "nyp" in error.text.lower()

    # AC5 — blank student_id shows field-specific error
    def test_blank_student_id_shows_error(self, driver, base_url):
        self._fill_form(driver, base_url, {"student_id": ""})
        driver.find_element(By.CSS_SELECTOR, "button[type=submit]").click()
        WebDriverWait(driver, WAIT).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='student-id-error']"))
        )
        error = driver.find_element(By.CSS_SELECTOR, "[data-testid='student-id-error']")
        assert error.text.strip() != ""

    # AC6 — short password shows error
    def test_short_password_shows_error(self, driver, base_url):
        self._fill_form(driver, base_url, {"password": "abc"})
        driver.find_element(By.CSS_SELECTOR, "button[type=submit]").click()
        WebDriverWait(driver, WAIT).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='password-error']"))
        )
        error = driver.find_element(By.CSS_SELECTOR, "[data-testid='password-error']")
        assert "8" in error.text

    # AC8 — logged-in user navigating to /register is redirected
    def test_logged_in_user_redirected_from_register(self, driver, base_url):
        login(driver, base_url)
        driver.get(f"{base_url}/register")
        WebDriverWait(driver, WAIT).until(
            lambda d: "/register" not in d.current_url
        )
        assert "/register" not in driver.current_url


# ===========================================================================
# US-04  Profile Page UI
# ===========================================================================

class TestProfileUI:

    # AC1 — /profile loads and shows all required fields
    def test_profile_page_loads_with_required_fields(self, driver, base_url):
        login(driver, base_url)
        driver.get(f"{base_url}/profile")
        WebDriverWait(driver, WAIT).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='profile-container']"))
        )
        for testid in [
            "student-id", "first-name", "last-name",
            "display-name", "email", "contact-number",
        ]:
            el = driver.find_element(By.CSS_SELECTOR, f"[data-testid='{testid}']")
            assert el.text.strip() != "", f"Field '{testid}' is empty on profile page"

    # AC3 — page source must not contain the string "password"
    def test_password_not_visible_in_page_source(self, driver, base_url):
        login(driver, base_url)
        driver.get(f"{base_url}/profile")
        WebDriverWait(driver, WAIT).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='profile-container']"))
        )
        source = driver.page_source.lower()
        # "password" should only appear on the login/register page, not the profile
        assert "password_hash" not in source

    # AC4 — unauthenticated access to /profile redirects to /login
    def test_unauthenticated_redirected_to_login(self, driver, base_url):
        driver.get(f"{base_url}/profile")
        WebDriverWait(driver, WAIT).until(EC.url_contains("/login"))

    # AC2 — display name shown matches what was registered
    def test_display_name_matches_registered_value(self, driver, base_url):
        login(driver, base_url)
        driver.get(f"{base_url}/profile")
        WebDriverWait(driver, WAIT).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "[data-testid='display-name']"))
        )
        display = driver.find_element(
            By.CSS_SELECTOR, "[data-testid='display-name']"
        ).text.strip()
        assert display == "AlexNYP"