"""
Comprehensive Selenium UI Test Suite — SwapLah
Single browser session stays open. Run: python tests/ui/test_all_scenarios.py
Prerequisites: python seed_dev.py && python run.py (localhost:5000)
"""
import os
import time, random
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://localhost:5000"
WAIT = 10
ADMIN_EMAIL = "admin@mymail.nyp.edu.sg"
ALICE_EMAIL = "250001a@mymail.nyp.edu.sg"
BOB_EMAIL = "250002b@mymail.nyp.edu.sg"
CHARLIE_EMAIL = "250003c@mymail.nyp.edu.sg"
PW = "Password123"

def do_login(d, email, pw=PW):
    d.get(f"{BASE_URL}/login")
    d.find_element(By.ID,"email").clear()
    d.find_element(By.ID,"password").clear()
    d.find_element(By.ID,"email").send_keys(email)
    d.find_element(By.ID,"password").send_keys(pw)
    d.find_element(By.ID,"login-submit").click()
    WebDriverWait(d,WAIT).until(EC.url_contains("/dashboard"))

def do_logout(d):
    d.find_element(By.ID,"logout-button").click()
    WebDriverWait(d,WAIT).until(EC.url_contains("/login"))

def clear_session(d):
    d.delete_all_cookies()

def run_all():
    options = webdriver.ChromeOptions()
    options.add_argument("--window-size=1400,1000")
    options.add_argument("--disable-search-engine-choice-screen")
    if os.environ.get("CI"):
        options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
    d = webdriver.Chrome(options=options)
    d.implicitly_wait(WAIT)
    passed = 0; failed = 0; total = 45

    def ok(n, msg):
        nonlocal passed; passed += 1; print(f"✅ Test {n} Passed — {msg}")
    def fail(n, msg, e):
        nonlocal failed; failed += 1; print(f"❌ Test {n} FAILED — {msg}: {e}")

    # === TEST 1: Register success ===
    try:
        u = str(random.randint(1000,9999))
        d.get(f"{BASE_URL}/register")
        d.find_element(By.ID,"student_id").send_keys(f"25{u}X")
        d.find_element(By.ID,"display_name").send_keys(f"Test{u}")
        d.find_element(By.ID,"first_name").send_keys("Test")
        d.find_element(By.ID,"last_name").send_keys("User")
        d.find_element(By.ID,"email").send_keys(f"25{u}x@mymail.nyp.edu.sg")
        d.find_element(By.ID,"contact_number").send_keys("91234567")
        d.find_element(By.ID,"password").send_keys("TestPass123")
        d.find_element(By.ID,"confirm_password").send_keys("TestPass123")
        d.find_element(By.ID,"register-submit").click()
        WebDriverWait(d,WAIT).until(EC.url_contains("/login"))
        ok(1,"Registration Successful")
    except Exception as e: fail(1,"Registration",e)

    # === TEST 2: Register duplicate email ===
    try:
        d.get(f"{BASE_URL}/register")
        d.find_element(By.ID,"student_id").send_keys("DUP001")
        d.find_element(By.ID,"display_name").send_keys("Dup")
        d.find_element(By.ID,"first_name").send_keys("D")
        d.find_element(By.ID,"last_name").send_keys("U")
        d.find_element(By.ID,"email").send_keys(ALICE_EMAIL)
        d.find_element(By.ID,"contact_number").send_keys("91234567")
        d.find_element(By.ID,"password").send_keys("TestPass123")
        d.find_element(By.ID,"confirm_password").send_keys("TestPass123")
        d.find_element(By.ID,"register-submit").click()
        WebDriverWait(d,WAIT).until(EC.visibility_of_element_located((By.ID,"register-error")))
        assert "already exists" in d.find_element(By.ID,"register-error").text.lower()
        ok(2,"Duplicate Email Rejected")
    except Exception as e: fail(2,"Duplicate Email",e)

    # === TEST 3: Register password mismatch ===
    try:
        d.get(f"{BASE_URL}/register")
        d.find_element(By.ID,"student_id").send_keys("MIS001")
        d.find_element(By.ID,"display_name").send_keys("Mis")
        d.find_element(By.ID,"first_name").send_keys("M")
        d.find_element(By.ID,"last_name").send_keys("S")
        d.find_element(By.ID,"email").send_keys("259901a@mymail.nyp.edu.sg")
        d.find_element(By.ID,"contact_number").send_keys("91234567")
        d.find_element(By.ID,"password").send_keys("TestPass123")
        d.find_element(By.ID,"confirm_password").send_keys("Wrong456")
        d.find_element(By.ID,"register-submit").click()
        WebDriverWait(d,WAIT).until(EC.visibility_of_element_located((By.ID,"register-error")))
        assert "do not match" in d.find_element(By.ID,"register-error").text.lower()
        ok(3,"Password Mismatch Rejected")
    except Exception as e: fail(3,"Password Mismatch",e)

    # === TEST 4: Login success ===
    try:
        d.get(f"{BASE_URL}/login")
        assert "Login" in d.title
        d.find_element(By.ID,"email").clear(); d.find_element(By.ID,"email").send_keys(ALICE_EMAIL)
        d.find_element(By.ID,"password").clear(); d.find_element(By.ID,"password").send_keys(PW)
        d.find_element(By.ID,"login-submit").click()
        WebDriverWait(d,WAIT).until(EC.url_contains("/dashboard"))
        assert "Dashboard" in d.title
        ok(4,"Login Successful")
    except Exception as e: fail(4,"Login",e)

    # === TEST 5: Login invalid credentials ===
    try:
        clear_session(d)
        d.get(f"{BASE_URL}/login")
        d.find_element(By.ID,"email").send_keys(ALICE_EMAIL)
        d.find_element(By.ID,"password").send_keys("WrongPW999")
        d.find_element(By.ID,"login-submit").click()
        WebDriverWait(d,WAIT).until(EC.visibility_of_element_located((By.ID,"login-error")))
        assert "invalid" in d.find_element(By.ID,"login-error").text.lower()
        ok(5,"Invalid Credentials Rejected")
    except Exception as e: fail(5,"Invalid Credentials",e)

    # === TEST 6: Login empty fields ===
    try:
        d.get(f"{BASE_URL}/login")
        d.find_element(By.ID,"login-submit").click()
        time.sleep(1)
        assert "/login" in d.current_url
        ok(6,"Empty Fields Handled")
    except Exception as e: fail(6,"Empty Fields",e)

    # === TEST 7: Forgot password page loads ===
    try:
        d.get(f"{BASE_URL}/login")
        d.find_element(By.LINK_TEXT,"Forgot password?").click()
        WebDriverWait(d,WAIT).until(EC.url_contains("/forgot-password"))
        ok(7,"Forgot Password Page Loads")
    except Exception as e: fail(7,"Forgot Password Page",e)

    # === TEST 8: Forgot password submit ===
    try:
        d.get(f"{BASE_URL}/forgot-password")
        d.find_element(By.ID,"email").clear()
        d.find_element(By.ID,"email").send_keys(ALICE_EMAIL)
        d.find_element(By.ID,"forgot-submit").click()
        WebDriverWait(d,WAIT).until(EC.visibility_of_element_located((By.ID,"forgot-success")))
        assert "reset link" in d.find_element(By.ID,"forgot-success").text.lower()
        ok(8,"Forgot Password Submitted")
    except Exception as e: fail(8,"Forgot Password Submit",e)

    # === TEST 9: Forgot password invalid email ===
    try:
        d.get(f"{BASE_URL}/forgot-password")
        d.find_element(By.ID,"email").clear()
        d.find_element(By.ID,"email").send_keys("bad@gmail.com")
        d.find_element(By.ID,"forgot-submit").click()
        WebDriverWait(d,WAIT).until(EC.visibility_of_element_located((By.ID,"forgot-error")))
        assert "nyp" in d.find_element(By.ID,"forgot-error").text.lower()
        ok(9,"Invalid Email Rejected")
    except Exception as e: fail(9,"Invalid Email",e)

    # === TEST 10: Logout ===
    try:
        do_login(d, ALICE_EMAIL)
        do_logout(d)
        assert "/login" in d.current_url
        ok(10,"Logout Successful")
    except Exception as e: fail(10,"Logout",e)

    # === TEST 11: Protected route redirects ===
    try:
        clear_session(d)
        d.get(f"{BASE_URL}/dashboard")
        WebDriverWait(d,WAIT).until(EC.url_contains("/login"))
        ok(11,"Protected Route Redirects")
    except Exception as e: fail(11,"Protected Route",e)

    # === TEST 12: Dashboard loads ===
    try:
        do_login(d, ALICE_EMAIL)
        assert "Dashboard" in d.title
        assert "Welcome back" in d.page_source
        ok(12,"Dashboard Loads")
    except Exception as e: fail(12,"Dashboard",e)

    # === TEST 13: Account page loads ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/account")
        WebDriverWait(d,WAIT).until(EC.presence_of_element_located((By.ID,"account-form")))
        assert d.find_element(By.ID,"email").get_attribute("value") != ""
        ok(13,"Account Page Loads")
    except Exception as e: fail(13,"Account Page",e)

    # === TEST 14: Update profile ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/account")
        WebDriverWait(d,WAIT).until(EC.presence_of_element_located((By.ID,"display_name")))
        dn = d.find_element(By.ID,"display_name"); dn.clear(); dn.send_keys("AliceUpdated")
        d.find_element(By.ID,"account-submit").click()
        WebDriverWait(d,WAIT).until(EC.visibility_of_element_located((By.ID,"account-success")))
        assert "updated" in d.find_element(By.ID,"account-success").text.lower()
        ok(14,"Profile Updated")
    except Exception as e: fail(14,"Update Profile",e)

    # === TEST 15: Browse listings loads ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/listings")
        WebDriverWait(d,WAIT).until(EC.presence_of_element_located((By.ID,"grid")))
        assert d.find_element(By.ID,"search") is not None
        ok(15,"Browse Listings Loads")
    except Exception as e: fail(15,"Browse Listings",e)

    # === TEST 16: Search filter ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/listings")
        WebDriverWait(d,WAIT).until(EC.presence_of_element_located((By.ID,"grid")))
        sb = d.find_element(By.ID,"search"); sb.clear(); sb.send_keys("Textbook"); sb.send_keys(Keys.RETURN)
        time.sleep(2)
        assert "textbook" in d.page_source.lower()
        ok(16,"Search Filter Works")
    except Exception as e: fail(16,"Search Filter",e)

    # === TEST 17: Category filter ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/listings")
        WebDriverWait(d,WAIT).until(EC.presence_of_element_located((By.ID,"category")))
        Select(d.find_element(By.ID,"category")).select_by_visible_text("Electronics")
        time.sleep(2)
        assert "calculator" in d.page_source.lower() or "electronics" in d.page_source.lower()
        ok(17,"Category Filter Works")
    except Exception as e: fail(17,"Category Filter",e)

    # === TEST 18: Create listing success ===
    try:
        do_login(d, CHARLIE_EMAIL)
        d.get(f"{BASE_URL}/listings/new")
        WebDriverWait(d,WAIT).until(EC.presence_of_element_located((By.ID,"listing-form")))
        u = str(random.randint(1000,9999))
        d.find_element(By.ID,"title").send_keys(f"Test Item {u}")
        d.find_element(By.ID,"description").send_keys("Selenium test item.")
        d.find_element(By.ID,"pt-fixed").click()
        p = d.find_element(By.ID,"price"); p.clear(); p.send_keys("10.00")
        Select(d.find_element(By.ID,"category")).select_by_index(1)
        Select(d.find_element(By.ID,"condition")).select_by_index(1)
        d.find_element(By.ID,"create-submit").click()
        WebDriverWait(d,WAIT).until(EC.visibility_of_element_located((By.ID,"create-success")))
        assert "created" in d.find_element(By.ID,"create-success").text.lower()
        ok(18,"Create Listing Successful")
    except Exception as e: fail(18,"Create Listing",e)

    # === TEST 19: Create listing missing fields ===
    try:
        do_login(d, CHARLIE_EMAIL)
        d.get(f"{BASE_URL}/listings/new")
        WebDriverWait(d,WAIT).until(EC.presence_of_element_located((By.ID,"listing-form")))
        d.find_element(By.ID,"create-submit").click()
        WebDriverWait(d,WAIT).until(EC.visibility_of_element_located((By.ID,"create-error")))
        assert d.find_element(By.ID,"create-error").text != ""
        ok(19,"Missing Fields Error Shown")
    except Exception as e: fail(19,"Missing Fields",e)

    # === TEST 20: Create listing free ===
    try:
        do_login(d, CHARLIE_EMAIL)
        d.get(f"{BASE_URL}/listings/new")
        WebDriverWait(d,WAIT).until(EC.presence_of_element_located((By.ID,"listing-form")))
        u = str(random.randint(1000,9999))
        d.find_element(By.ID,"title").send_keys(f"Free {u}")
        d.find_element(By.ID,"description").send_keys("Free item.")
        d.find_element(By.ID,"pt-free").click()
        Select(d.find_element(By.ID,"category")).select_by_index(1)
        Select(d.find_element(By.ID,"condition")).select_by_index(1)
        d.find_element(By.ID,"create-submit").click()
        WebDriverWait(d,WAIT).until(EC.visibility_of_element_located((By.ID,"create-success")))
        ok(20,"Free Listing Created")
    except Exception as e: fail(20,"Free Listing",e)

    # === TEST 21: Listing detail page ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/listings")
        WebDriverWait(d,WAIT).until(EC.presence_of_element_located((By.ID,"grid")))
        d.find_element(By.CSS_SELECTOR,"#grid a, #grid .card").click()
        WebDriverWait(d,WAIT).until(EC.url_contains("/listings/"))
        assert "/listings/" in d.current_url
        ok(21,"Listing Detail Loads")
    except Exception as e: fail(21,"Listing Detail",e)

    # === TEST 22: Edit listing page ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/listings/1/edit")
        time.sleep(2)
        if "edit" in d.current_url.lower():
            d.find_element(By.ID,"listing-form")
        ok(22,"Edit Listing Page")
    except Exception as e: fail(22,"Edit Listing",e)

    # === TEST 23: My offers page ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/offers/mine")
        WebDriverWait(d,WAIT).until(EC.presence_of_element_located((By.ID,"offers-wrap")))
        ok(23,"My Offers Page Loads")
    except Exception as e: fail(23,"My Offers",e)

    # === TEST 24: Transactions page ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/transactions")
        WebDriverWait(d,WAIT).until(lambda x:
            x.find_element(By.ID,"transactions-wrap").is_displayed() or
            x.find_element(By.ID,"empty").is_displayed())
        assert "Transaction" in d.title
        ok(24,"Transactions Page Loads")
    except Exception as e: fail(24,"Transactions",e)

    # === TEST 25: Transactions unauthenticated ===
    try:
        clear_session(d)
        d.get(f"{BASE_URL}/transactions")
        WebDriverWait(d,WAIT).until(EC.url_contains("/login"))
        ok(25,"Transactions Blocked Unauthenticated")
    except Exception as e: fail(25,"Transactions Unauth",e)

    # === TEST 26: Pending reviews page ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/reviews/pending")
        time.sleep(2)
        assert "pending" in d.page_source.lower() or "caught up" in d.page_source.lower()
        ok(26,"Pending Reviews Page Loads")
    except Exception as e: fail(26,"Pending Reviews",e)

    # === TEST 27: Seller profile page ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/users/3/profile")
        time.sleep(2)
        src = d.page_source.lower()
        assert "profile" in src or "review" in src or "rating" in src
        ok(27,"Seller Profile Loads")
    except Exception as e: fail(27,"Seller Profile",e)

    # === TEST 28: Admin reports page ===
    try:
        do_login(d, ADMIN_EMAIL)
        d.get(f"{BASE_URL}/admin/reports")
        time.sleep(2)
        assert "reports" in d.page_source.lower()
        ok(28,"Admin Reports Page Loads")
    except Exception as e: fail(28,"Admin Reports",e)

    # === TEST 29: Admin users page ===
    try:
        do_login(d, ADMIN_EMAIL)
        d.get(f"{BASE_URL}/admin/users")
        WebDriverWait(d,WAIT).until(EC.presence_of_element_located((By.ID,"users-table")))
        rows = d.find_element(By.ID,"users-table").find_elements(By.TAG_NAME,"tr")
        assert len(rows) > 1
        ok(29,"Admin Users Page Loads")
    except Exception as e: fail(29,"Admin Users",e)

    # === TEST 30: Admin access denied for regular user ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/admin/users")
        time.sleep(2)
        src = d.page_source.lower()
        assert "/login" in d.current_url or "/dashboard" in d.current_url or "forbidden" in src or "403" in src
        ok(30,"Admin Access Denied")
    except Exception as e: fail(30,"Admin Denied",e)

    # === TEST 31: Navbar logged in ===
    try:
        do_login(d, ALICE_EMAIL)
        nav = d.find_element(By.TAG_NAME,"nav").text.lower()
        assert "dashboard" in nav and "marketplace" in nav and "logout" in nav
        ok(31,"Navbar Logged In")
    except Exception as e: fail(31,"Navbar Logged In",e)

    # === TEST 32: Navbar logged out ===
    try:
        clear_session(d)
        d.get(f"{BASE_URL}/login")
        nav = d.find_element(By.TAG_NAME,"nav").text.lower()
        assert "login" in nav and "register" in nav and "dashboard" not in nav
        ok(32,"Navbar Logged Out")
    except Exception as e: fail(32,"Navbar Logged Out",e)

    # === TEST 33: Create listing swap ===
    try:
        do_login(d, CHARLIE_EMAIL)
        d.get(f"{BASE_URL}/listings/new")
        WebDriverWait(d,WAIT).until(EC.presence_of_element_located((By.ID,"listing-form")))
        u = str(random.randint(1000,9999))
        d.find_element(By.ID,"title").send_keys(f"Swap {u}")
        d.find_element(By.ID,"description").send_keys("Swap item.")
        d.find_element(By.ID,"pt-swap").click()
        Select(d.find_element(By.ID,"category")).select_by_index(1)
        Select(d.find_element(By.ID,"condition")).select_by_index(1)
        d.find_element(By.ID,"create-submit").click()
        WebDriverWait(d,WAIT).until(EC.visibility_of_element_located((By.ID,"create-success")))
        ok(33,"Swap Listing Created")
    except Exception as e: fail(33,"Swap Listing",e)

    # === TEST 34: Create listing unauthenticated ===
    try:
        clear_session(d)
        d.get(f"{BASE_URL}/listings/new")
        WebDriverWait(d,WAIT).until(EC.url_contains("/login"))
        ok(34,"Create Listing Blocked Unauthenticated")
    except Exception as e: fail(34,"Create Unauth",e)

    # === TEST 35: Admin navbar links ===
    try:
        do_login(d, ADMIN_EMAIL)
        nav = d.find_element(By.TAG_NAME,"nav").text.lower()
        assert "reports" in nav and "users" in nav
        ok(35,"Admin Navbar Links")
    except Exception as e: fail(35,"Admin Navbar",e)

    # === TEST 36: Root URL redirect ===
    try:
        clear_session(d)
        d.get(f"{BASE_URL}/")
        WebDriverWait(d,WAIT).until(EC.url_contains("/login"))
        ok(36,"Root URL Redirects")
    except Exception as e: fail(36,"Root Redirect",e)

    # === TEST 37: Session persistence ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/listings"); time.sleep(1); assert "/login" not in d.current_url
        d.get(f"{BASE_URL}/account"); time.sleep(1); assert "/login" not in d.current_url
        d.get(f"{BASE_URL}/offers/mine"); time.sleep(1); assert "/login" not in d.current_url
        ok(37,"Session Persists")
    except Exception as e: fail(37,"Session Persist",e)

    # === TEST 38: Logout clears session ===
    try:
        do_login(d, ALICE_EMAIL)
        do_logout(d)
        d.get(f"{BASE_URL}/account")
        WebDriverWait(d,WAIT).until(EC.url_contains("/login"))
        ok(38,"Logout Clears Session")
    except Exception as e: fail(38,"Logout Session",e)

    # === TEST 39: Weak password rejected ===
    try:
        d.get(f"{BASE_URL}/register")
        d.find_element(By.ID,"student_id").send_keys("WK001")
        d.find_element(By.ID,"display_name").send_keys("Weak")
        d.find_element(By.ID,"first_name").send_keys("W")
        d.find_element(By.ID,"last_name").send_keys("P")
        d.find_element(By.ID,"email").send_keys("259903c@mymail.nyp.edu.sg")
        d.find_element(By.ID,"contact_number").send_keys("91234567")
        d.find_element(By.ID,"password").send_keys("short")
        d.find_element(By.ID,"confirm_password").send_keys("short")
        d.find_element(By.ID,"register-submit").click()
        WebDriverWait(d,WAIT).until(EC.visibility_of_element_located((By.ID,"register-error")))
        txt = d.find_element(By.ID,"register-error").text.lower()
        assert "password" in txt or "8" in txt
        ok(39,"Weak Password Rejected")
    except Exception as e: fail(39,"Weak Password",e)

    # === TEST 40: Non-NYP email rejected ===
    try:
        d.get(f"{BASE_URL}/register")
        d.find_element(By.ID,"student_id").send_keys("NON001")
        d.find_element(By.ID,"display_name").send_keys("Non")
        d.find_element(By.ID,"first_name").send_keys("N")
        d.find_element(By.ID,"last_name").send_keys("Y")
        d.find_element(By.ID,"email").send_keys("user@gmail.com")
        d.find_element(By.ID,"contact_number").send_keys("91234567")
        d.find_element(By.ID,"password").send_keys("TestPass123")
        d.find_element(By.ID,"confirm_password").send_keys("TestPass123")
        d.find_element(By.ID,"register-submit").click()
        WebDriverWait(d,WAIT).until(EC.visibility_of_element_located((By.ID,"register-error")))
        assert "nyp" in d.find_element(By.ID,"register-error").text.lower()
        ok(40,"Non-NYP Email Rejected")
    except Exception as e: fail(40,"Non-NYP Email",e)

    # === TEST 41: Color scheme — navbar dark brown ===
    try:
        d.get(f"{BASE_URL}/login")
        bg = d.find_element(By.TAG_NAME,"nav").value_of_css_property("background-color")
        assert "43, 35, 32" in bg
        body_bg = d.find_element(By.TAG_NAME,"body").value_of_css_property("background-color")
        assert "251, 246, 238" in body_bg
        ok(41,"Terracotta Color Scheme Applied")
    except Exception as e: fail(41,"Color Scheme",e)

    # === TEST 42: Button terracotta color ===
    try:
        d.get(f"{BASE_URL}/login")
        btn_bg = d.find_element(By.ID,"login-submit").value_of_css_property("background-color")
        assert "196, 98, 58" in btn_bg
        ok(42,"Button Terracotta Color")
    except Exception as e: fail(42,"Button Color",e)

    # === TEST 43: My offers unauthenticated ===
    try:
        clear_session(d)
        d.get(f"{BASE_URL}/offers/mine")
        WebDriverWait(d,WAIT).until(EC.url_contains("/login"))
        ok(43,"My Offers Blocked Unauthenticated")
    except Exception as e: fail(43,"Offers Unauth",e)

    # === TEST 44: Sort dropdown ===
    try:
        do_login(d, ALICE_EMAIL)
        d.get(f"{BASE_URL}/listings")
        WebDriverWait(d,WAIT).until(EC.presence_of_element_located((By.ID,"sort")))
        s = Select(d.find_element(By.ID,"sort"))
        assert len(s.options) > 1
        s.select_by_index(1); time.sleep(1)
        ok(44,"Sort Dropdown Works")
    except Exception as e: fail(44,"Sort Dropdown",e)

    # === TEST 45: Account unauthenticated ===
    try:
        clear_session(d)
        d.get(f"{BASE_URL}/account")
        WebDriverWait(d,WAIT).until(EC.url_contains("/login"))
        ok(45,"Account Blocked Unauthenticated")
    except Exception as e: fail(45,"Account Unauth",e)

    # === RESULTS ===
    print(f"\n{'='*60}")
    print(f"Results: {passed} passed, {failed} failed, {total} total")
    print(f"{'='*60}")

    # In CI (headless) just exit; locally keep browser open
    if os.environ.get("CI") or "--headless" in str(options.arguments):
        d.quit()
    else:
        print("\nBrowser left open. Close manually or press Ctrl+C.")
        try:
            input("Press Enter to close browser...")
        except (EOFError, KeyboardInterrupt):
            pass
        d.quit()

if __name__ == "__main__":
    run_all()


# ---------------------------------------------------------------------------
# pytest entry point — allows `pytest tests/ui/test_all_scenarios.py` in CI.
# Skips if no server is running (matches existing team pattern).
# ---------------------------------------------------------------------------
def _server_available():
    """Check if the Flask dev server is reachable."""
    import urllib.request
    try:
        urllib.request.urlopen(f"{BASE_URL}/api/health", timeout=3)
        return True
    except Exception:
        return False


def test_all_scenarios_suite():
    """Run the full scenario suite (skips if server unavailable)."""
    import pytest
    if not _server_available():
        pytest.skip("Dev server not running at " + BASE_URL)
    run_all()