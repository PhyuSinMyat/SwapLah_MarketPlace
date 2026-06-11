# SwapLah — Authentication Module (Sprint 3, Team 5)

Authentication-focused implementation covering **US-05** (Profile Update) and
**US-25** (Logout). All 36 tests pass with zero dependencies beyond Flask and
Python's standard library.

---

## Project Structure

```
swaplah/
├── app/
│   ├── __init__.py            # Flask app factory (create_app)
│   ├── database.py            # sqlite3 helper — get_db, init_db, hash_password
│   ├── auth/
│   │   ├── __init__.py
│   │   └── routes.py          # POST /api/auth/login
│   │                          # POST /api/auth/logout  (US-25)
│   │                          # GET  /api/auth/listings/new  (protected sample)
│   │                          # GET  /api/auth/status
│   └── profile/
│       ├── __init__.py
│       ├── validators.py      # Pure validation helpers (unit-tested)
│       └── routes.py          # GET  /profile
│                              # PUT  /api/profile/<user_id>  (US-05)
├── tests/
│   ├── base.py                # SwapLahTestCase — shared setUp/tearDown
│   ├── unit/
│   │   └── test_validators.py # 17 unit tests (TC-PRF-005–009 + coverage)
│   ├── api/
│   │   ├── test_profile.py    # 11 integration tests (TC-PRF-001–011)
│   │   └── test_logout.py     # 8 integration tests (TC-LGT-001–004 + regression)
│   └── ui/
│       └── test_logout.py     # 2 Selenium tests (TC-LGT-005–006, skipped w/o ChromeDriver)
├── wsgi.py                    # Flask entry point
├── requirements.txt
├── setup.cfg                  # pytest + coverage config
├── .pylintrc                  # pylint threshold (>=7.0)
└── .gitlab-ci.yml             # validate → test → ui-test pipeline
```

---

## Running Tests

### Without pytest (built-in only)
```bash
python -m unittest tests.unit.test_validators tests.api.test_profile tests.api.test_logout -v
```

### With pytest + coverage (CI environment)
```bash
pip install pytest pytest-cov
pytest tests/unit/ tests/api/ --cov=app --cov-report=term-missing -v
```

### Selenium UI tests (requires ChromeDriver + running server)
```bash
flask --app wsgi run &
SELENIUM_BASE_URL=http://localhost:5000 python -m unittest tests.ui.test_logout -v
```

---

## Test Coverage Map

| Test ID      | Description                                     | Type        | Status |
|--------------|-------------------------------------------------|-------------|--------|
| TC-PRF-001   | Valid profile update persists to DB             | Integration | ✅     |
| TC-PRF-002   | Updated fields reflected on profile page        | Integration | ✅     |
| TC-PRF-003   | Email modification rejected — HTTP 403          | Integration | ✅     |
| TC-PRF-004   | Student ID modification rejected — HTTP 403     | Integration | ✅     |
| TC-PRF-005   | Blank display_name rejected — HTTP 400          | Integration | ✅     |
| TC-PRF-006   | Non-numeric contact number rejected — HTTP 400  | Integration | ✅     |
| TC-PRF-007   | Contact number < 8 digits rejected — HTTP 400   | Integration | ✅     |
| TC-PRF-008   | Exactly 8-digit contact number accepted         | Integration | ✅     |
| TC-PRF-009   | Cross-user update rejected — HTTP 403           | Integration | ✅     |
| TC-PRF-010   | Unauthenticated PUT rejected — HTTP 401         | Integration | ✅     |
| TC-PRF-011   | Unauthenticated GET /profile redirects to login | Integration | ✅     |
| TC-LGT-001   | Active session logout returns HTTP 200          | Integration | ✅     |
| TC-LGT-002   | Protected route blocked after logout — 401      | Integration | ✅     |
| TC-LGT-003   | Replayed token after logout rejected — 401      | Integration | ✅     |
| TC-LGT-004   | Logout with no session — HTTP 401               | Integration | ✅     |
| TC-LGT-005   | Logout button redirects to /login               | Selenium    | ⏭️ skip (no ChromeDriver) |
| TC-LGT-006   | Back button after logout blocked                | Selenium    | ⏭️ skip (no ChromeDriver) |

---

## Key Design Decisions

**Token store** — `_active_tokens` is a module-level dict in `app/auth/routes.py`.
Logout removes the token immediately, so replayed tokens are rejected server-side
(addresses the risk flagged in the US-25 test plan).

**Immutable fields** — Email and Student ID are checked in `enforce_immutable_fields()`
before any DB write, not on the frontend, satisfying the server-side enforcement risk.

**Ownership check** — `check_profile_ownership()` compares the session user ID
(extracted from the token) against the URL parameter, never the request body.
This addresses the risk of a client-supplied user ID bypass.

**Test isolation** — every test injects a fresh `sqlite3.connect(":memory:")`
connection via `set_test_connection()` and clears it in `tearDown()`.
No test leaves data that can affect another test.
