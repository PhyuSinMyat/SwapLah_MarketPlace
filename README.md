# SwapLah — Student Co-op Marketplace

A web-based marketplace where NYP students buy, sell, and swap pre-owned items
(textbooks, lab equipment, electronics). Built for IT2112 (26S1), Team 5.

> **Sprint Status:** Sprints 1–5 complete across all epics (Auth, Listings,
> Offers & Transactions, Reviews & Trust, Admin & Reports). Latest full-suite
> run: 971 unit+API tests passing at 96% combined coverage (1786 statements,
> 76 missed), plus 64 Selenium UI tests. Unit-test-only coverage is 63%
> app-wide; `app/offers/` (this repo's Offers & Transactions module) and
> every pure-logic `validators.py`/`utils.py` module are at 100% either way.
> `pylint app`: 9.93/10.

---

## Team — IT2112 (26S1), Team 5

| Name | Student ID | Primary epic |
|------|------------|--------------|
| Bhargavi Venkatesh | 253024C | Auth & Profile (US-01/04/11/14/21/24/31/34/41/44) |
| Abdul Malik Shafiya Sulthana | 241369C | Listings (US-06/07/16/17/26/27/36/37/46/47) |
| Phyu Sin Myat | 253441E | Offers & Transactions (US-02/03/12/13/22/23/32/33/42/43); CI/CD pipeline  |
| Anson Lee Kuan Ching | 241368J | Reviews & Trust (US-09/10/19/20/29/30/39/40/49/50); CI/CD pipeline |
| Darian Oh Kai Jie | 241018J | Admin Management (US-05/08/15/18/25/28/35/38/45/48) |

Each member's AI usage is logged
individually in `AI/<student-id>_AI_LOG.md` (see [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md) §6).

---

## Features / User Stories

What a user can actually do, grouped by epic (see [API endpoints](#api-endpoints)
below for the full endpoint-level mapping to user stories):

- **Auth & Profile** — register and log in as an NYP student; log out and end
  the session; view your own profile or another user's (own edits only); a
  parallel JWT-based flow backs the profile-update API.
- **Listings** — create a listing to sell or swap an item; edit your own
  listing; browse and view every active listing on the platform.
- **Offers & Transactions** — make a price or swap offer on someone else's
  listing; as the seller, view all pending offers on your listing and accept
  one (auto-rejecting the rest) or reject a single offer; as a buyer, track
  every offer you've made; both sides can view their transaction history and
  drill into a single transaction's status.
- **Reviews & Trust** — leave a review once a transaction is completed
  (accepted); see a seller's average rating, review count, and rating
  breakdown on their profile; sellers get one public response per review;
  users see which of their completed transactions are still awaiting a
  review from them; either side can report an inappropriate review.
- **Reports** — report an inappropriate listing; view the reports you've
  submitted and their outcome.
- **Admin Management** — suspend or reinstate a user; search/filter the user
  list by name, email, student ID, status, or role; view a platform-stats
  dashboard and an audit log of every admin action taken; oversee every
  listing including soft-deleted ones, and restore a removed listing; one
  screen moderates both reported listings and reported reviews together.

---

## Tech stack

| Layer | Choice |
|-------|--------|
| Backend | Python 3.11 + Flask 3.0 |
| Database | SQLite |
| Frontend | HTML5 + Bootstrap 5 |
| FE ↔ BE | REST API (JSON) |
| Tests | pytest, pytest-cov, Selenium |
| CI/CD | GitLab pipeline (lint → test → security → security-gate) |

---

## Project structure

```
.
├── app/                      Application code
│   ├── __init__.py           Flask app factory (registers blueprints)
│   ├── core.py               Shared routes — GET /api/health
│   ├── db.py                 DB connection helpers + schema init
│   ├── auth/                 Auth & Profile epic (US-01/04)
│   ├── listings/             Listings epic (US-06/07/16/17/26/27/36/37/46/47)
│   ├── offers/               Offers & Transactions epic (US-02/03/12/13/22/23/32/33/42/43)
│   ├── reviews/              Reviews & Trust epic (US-09/10/19/20/29/30/39/40/49/50)
│   ├── admin/                Admin Management epic (US-08/25/28/35/36/38/45/48)
│   │   ├── routes.py         User suspend/reinstate + report moderation
│   │   ├── dashboard.py      US-25 — Admin dashboard (platform stats)
│   │   ├── audit.py          US-35 — Admin action audit log
│   │   ├── restore.py        US-28 — Restore a removed listing
│   │   └── pages.py          US-36/45/48 — Server-rendered admin screens
│   ├── reports/              Reports epic (US-05/15/18)
│   ├── templates/            Jinja2 templates (base.html, auth/, dashboard.html, reviews/, admin/)
│   └── static/               CSS + shared client-side JS (auth.js)
├── tests/
│   ├── unit/                 Pure-logic unit tests (397 tests)
│   ├── api/                  Endpoint tests, positive + negative (574 tests)
│   └── ui/                   Selenium UI tests (64 tests) + screenshot-on-failure hook
├── AI/                       AI usage logs (assignment requirement)
├── seed_dev.py               Local dev data seeder
├── run.py                    Dev server entry point
├── requirements.txt
├── setup.cfg                 pylint + pytest + coverage config
├── .gitlab-ci.yml            CI/CD pipeline
└── .env.example              Copy to .env (gitignored) and fill in
```

---

## Getting started

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create your local env file (never commit .env)
copy .env.example .env        # Windows  (cp on macOS/Linux)
#    then set a real SECRET_KEY inside .env

# 4. Seed shared demo data (recommended — gives everyone the same accounts)
python seed_dev.py

# 5. Run the dev server
python run.py                 # http://localhost:5000
```

Quick check the server is up: `GET http://localhost:5000/api/health` → `{"status": "ok"}`.

### How the team shares data

The database (`swaplah.db`) is a local SQLite file and is **deliberately not
committed to git** (see `.gitignore`) — a binary DB causes merge conflicts and
would leak password hashes into the repo. This is why an account you register
on one machine does not exist on another: each machine has its own file.

To get a consistent dataset on every machine, run `python seed_dev.py` after
cloning. It is idempotent (safe to re-run) and creates these loginable accounts:

| Email | Password | Role |
|-------|----------|------|
| `admin@mymail.nyp.edu.sg` | `Password123` | Admin |
| `241369c@mymail.nyp.edu.sg` | `Password123` | Student (Shafiya) |
| `267367c@mymail.nyp.edu.sg` | `Password123` | Student (henry) |
| `250001a@mymail.nyp.edu.sg` | `Password123` | Student (Alice) |
| `250002b@mymail.nyp.edu.sg` | `Password123` | Student (Bob) |
| `250003c@mymail.nyp.edu.sg` | `Password123` | Student (Charlie) |

Admin actions live under a single dedicated `admin@` account, kept separate
from the personal student accounts. On a machine where an account already
exists, the seeder leaves its original password untouched; the `Password123`
above applies only to accounts created fresh by the seed.

If you need to share a *specific* real dataset instead of seeded demo data,
add new rows to `seed_dev.py` and commit that — never commit the `.db` file.

---

## Configuration

All variables are read in `app/__init__.py` (or, where noted, closer to
where they're used) with a safe default, so the app runs even with a bare
`.env`; set real values before deploying anywhere but a local machine. Full
list with placeholder values in [`.env.example`](.env.example):

| Variable | Default | Purpose |
|----------|---------|---------|
| `SECRET_KEY` | random per-process | Flask session-signing key. Must be a fixed value shared across restarts in any real deployment — a random default invalidates every session on restart |
| `DATABASE` | `swaplah.db` | Path to the SQLite file |
| `JWT_SECRET_KEY` | random per-process | HMAC secret for the JWT auth flow (US-31/34); same restart caveat as `SECRET_KEY` |
| `JWT_EXP_SECONDS` | `3600` | JWT token lifetime, in seconds |
| `INACTIVITY_TIMEOUT_SECONDS` | `1800` | Auto-logout after this many seconds of inactivity |
| `SESSION_PERMANENT_SECONDS` | `1800` | Session cookie lifetime, in seconds |
| `SESSION_COOKIE_SECURE` | `false` | Set `true` in production so the session cookie is HTTPS-only |
| `UPLOAD_FOLDER` | `uploads` | Directory listing images are saved to |
| `MAX_CONTENT_LENGTH` | `5242880` (5 MB) | Max upload size, in bytes |
| `FLASK_DEBUG` | `false` | Flask debug/reloader mode — must stay `false` outside local dev (OWASP A02:2025) |
| `RATE_LIMIT_MAX_REQUESTS` | `5` | Max requests allowed per rate-limit window (e.g. login attempts) |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Length of the rate-limit window, in seconds |
| `RATE_LIMIT_DISABLED` | `false` | Set `true` only to disable rate limiting for automated tests (`app/rate_limit.py`) — never in a real deployment |

`ui-test` in CI sets its own `SECRET_KEY` (via the separate
`CI_UI_TEST_SECRET_KEY` GitLab variable — see [CI/CD pipeline](#cicd-pipeline)),
`DATABASE=ui_test.db`, and `RATE_LIMIT_DISABLED=true` so Selenium can log in
repeatedly without tripping the rate limiter.

---

## Testing

```bash
pytest                          # full suite + coverage report
pytest tests/unit --cov=app     # unit tests only, with coverage
pytest tests/api                # API tests only
pytest tests/ui                 # Selenium UI tests only (needs a running dev server)
pylint app --rcfile=setup.cfg   # code quality (must score >= 7.0)
```

Coverage target: ≥ 60% of application logic. Current: unit-test-only
coverage is 63% app-wide; combined unit+API coverage (the `coverage` CI
job — `pytest tests/unit tests/api --cov=app`) is 96% (1786 statements, 76
missed), since API tests exercise routes the unit suite reaches only
indirectly. `app/offers/routes.py` + `app/offers/validators.py` — the
Offers & Transactions module — is at 100% either way. `pylint app`: 9.93/10.

Test functions are named after wiki test-case IDs for traceability
(e.g. `test_tc_rev_001_buyer_reviews_seller`). UI tests that fail in CI
save a screenshot to `tests/ui/screenshots/` (see `tests/ui/conftest.py`),
uploaded as a pipeline artifact so a headless-browser failure can be
diagnosed without a display.

---

## API endpoints

### Core & Health
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/health` | public | Health check → `{"status":"ok"}` |

### Auth & Profile (US-01, US-04, US-21, US-24, US-31, US-34, US-41)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/register` | public | US-01 — Student account registration |
| POST | `/api/login` | public | US-01 — Login and start session |
| POST | `/api/logout` | required | US-41 - End authenticated browser session |
| PUT | `/api/profile` | required | US-44 - Update own profile information |
| GET | `/profile` | required | US-04 — View own profile |
| GET | `/profile/<user_id>` | required | US-04 — View user profile (403 if not self) |
| POST | `/api/auth/login` | public | US-31 — JWT login (used by the profile-update flow) |
| POST | `/api/auth/logout` | JWT | US-34/US-24 — Blacklist the JWT + end its tracked session |
| PUT | `/api/users/profile` | JWT | US-21 — Update own display name / names / contact number |

### Auth pages (server-rendered)
| Method | Route | Auth | Description |
|--------|-------|------|-------------|
| GET | `/register` | public | Registration form → `POST /api/register` |
| GET | `/login` | public | Login form → `POST /api/login` + `/api/auth/login` |
| GET | `/dashboard` | session | Post-login landing page; hosts the Logout button |
| GET | `/account` | session | View/update own profile (US-04 view + US-21 update) |

### Listings (US-06, US-07, US-16, US-17, US-26, US-27, US-36, US-37, US-46, US-47)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/listings` | required | US-06 — Create a new listing |
| PUT | `/api/listings/<id>` | required | US-07 — Edit own listing (owner only) |
| DELETE | `/api/listings/<id>` | required | US-26 — Soft-delete own listing (owner only) |
| GET | `/api/listings` | required | US-16/17/27/37/47 — Browse active listings; `?search=` (title+description), `?category=`, `?condition=`, `?sort=` (`price_asc`/`price_desc`/`date_asc`/`date_desc`, default newest-first), `?page=`/`?limit=` (default 10/page) |
| GET | `/api/listings/<id>` | required | US-46 — Single listing detail incl. seller's display name, email, contact number |

### Listings pages (server-rendered)
| Method | Route | Auth | Description |
|--------|-------|------|-------------|
| GET | `/listings` | session | US-16/17/26/27 — Marketplace browse page (search/filter/sort client-side against the API above) |
| GET | `/listings/new` | session | US-06 — Create-listing form |
| GET | `/listings/<id>/edit` | session | US-07 — Edit-listing form (403 if not owner) |
| GET | `/listings/<id>` | session | US-46 — Listing detail page; also hosts the Make Offer modal (US-02/03) and, for the owner, the Manage Offers accept/reject panel (US-12/13/22) |
| GET | `/uploads/<filename>` | public | Serves an uploaded listing image |

### Offers & Transactions (US-02, US-03, US-12, US-13, US-22, US-23, US-32, US-33, US-42, US-43)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/offers` | required | US-02/03 — Submit price or swap offer |
| GET | `/api/offers/listing/<id>` | required | US-12 — View pending offers (seller only) |
| PUT | `/api/offers/<id>/accept` | required | US-13 — Accept offer + auto-reject others |
| PUT | `/api/offers/<id>/reject` | required | US-22 — Reject a single pending offer |
| GET | `/api/offers/mine` | required | US-22/US-33 — View own submitted offers (buyer); aliased at `/api/offers/my` |
| GET | `/api/transactions` | required | US-23/US-32 — View own transaction history (buyer or seller) |
| GET | `/api/transactions/<id>` | required | US-42/US-43 — View a single transaction's status (404 if not a participant) |

### Offers & Transactions pages (server-rendered)
| Method | Route | Auth | Description |
|--------|-------|------|-------------|
| GET | `/offers/mine` | session | US-22/US-33 — My Offers page; aliased at `/my-offers` |
| GET | `/transactions` | session | US-23/US-32 — Transaction history page, including status per row |
| GET | `/transactions/<id>` | session | US-42/US-43 — Single transaction detail page (404 if not a participant) |

### Reviews & Trust (US-09, US-10, US-19/US-29, US-20, US-30, US-39, US-40, US-49, US-50)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/users/<id>/reviews` | required | US-09/US-20/US-30 — Reviews + average/count + rating breakdown |
| POST | `/api/reviews` | required | US-19/US-29 — Submit review for a completed (ACCEPTED) transaction |
| GET | `/users/<id>/profile` | required | US-10/US-30/US-49 — Seller profile page with rating summary (404 if seller suspended) |
| GET | `/transactions/<id>/review` | required | US-29 — Leave-review form page |
| POST | `/api/reviews/<id>/response` | required | US-39 — Seller's single public response to a review |
| GET | `/reviews/pending` | required | US-40 — My transactions awaiting a review from me |
| POST | `/api/reviews/<id>/report` | required | US-50 — Report an inappropriate review (PENDING → US-45 admin panel) |

### Admin Management (US-08, US-25, US-28, US-35, US-36, US-38, US-45, US-48)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/admin/users` | admin | US-08/US-38 — List all users; optional `?q=`/`?status=`/`?role=` search+filter (composable with AND) |
| POST | `/api/admin/users/<id>/suspend` | admin | US-08 — Suspend a non-admin user |
| POST | `/api/admin/users/<id>/reinstate` | admin | US-08 — Reinstate a suspended user |
| GET | `/api/admin/dashboard` | admin | US-25 — Platform stats summary (users, listings, transactions, reports) |
| GET | `/api/admin/audit-log` | admin | US-35 — Log of admin actions (suspend/reinstate/remove/restore etc.) |
| GET | `/api/admin/listings` | admin | US-36 — List every listing incl. soft-deleted, for admin oversight |
| GET | `/api/admin/listings/removed` | admin | US-28 — List removed (soft-deleted) listings |
| POST | `/api/admin/listings/<id>/restore` | admin | US-28 — Restore a removed listing |

### Admin pages (server-rendered)
| Method | Route | Auth | Description |
|--------|-------|------|-------------|
| GET | `/admin/reports` | admin | US-45/US-50 — Combined moderation screen: reported listings + reported reviews |
| POST | `/admin/reports/<id>/remove` | admin | US-45 — Plain-form fallback: remove the reported listing |
| POST | `/admin/reports/<id>/dismiss` | admin | US-45 — Plain-form fallback: dismiss the report, keep the listing |
| GET | `/admin/users` | admin | US-48 — User management screen (opposite-action suspend/reinstate control) |
| POST | `/admin/users/<id>/suspend` | admin | US-48 — Plain-form fallback: suspend a user |
| POST | `/admin/users/<id>/reinstate` | admin | US-48 — Plain-form fallback: reinstate a user |

Every `/admin/...` page enforces access control on the route itself (not by
hiding a nav link): unauthenticated → redirect to `/login`; authenticated
non-admin or suspended admin → `403`.

### Reports (US-05, US-15, US-18)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/reports` | required | US-15 — Report inappropriate listing |
| GET | `/api/reports/me` | required | US-18 — View your submitted reports |
| GET | `/api/admin/reports` | admin | US-05 — List all reports (admin) |
| POST | `/api/admin/reports/<id>/remove` | admin | US-05 — Remove listing + resolve |
| POST | `/api/admin/reports/<id>/dismiss` | admin | US-05 — Dismiss report, keep listing |

---

## CI/CD pipeline

Defined in [`.gitlab-ci.yml`](.gitlab-ci.yml). Every job fails the pipeline
immediately and correctly if its stage fails (no `allow_failure`). Stages:

1. **lint** — `pylint app --rcfile=setup.cfg` (build fails below score 7.0; current: 9.93/10)
2. **test** — four parallel jobs, each publishing a JUnit report so GitLab's
   Tests tab shows per-test pass/fail, not just console output:
   - `unit-test` — `pytest tests/unit --cov=app` (own coverage number, gates the unit-test-only figure)
   - `api-test` — `pytest tests/api` (spins up the app via the Flask test client)
   - `ui-test` — `pytest tests/ui` against a real subprocess-run dev server with
     headless Chromium; on any failure, `tests/ui/conftest.py` saves a
     screenshot, uploaded as a pipeline artifact (`tests/ui/screenshots/`)
   - `coverage` — combined `tests/unit` + `tests/api` run, reports Cobertura
     coverage to the MR diff view
3. **security** — GitLab-managed SAST (semgrep), Secret Detection, Dependency
   Scanning (Gemnasium), plus a custom `sbom` job generating a CycloneDX SBOM
   (`sbom.json`) from `requirements.txt`
4. **security-gate** — `scripts/check_security_reports.py` parses the three
   security jobs' JSON reports and fails the build (`sys.exit(1)`) if any
   Critical/High severity finding is present and unaddressed. Every finding
   this gate has ever caught — real fix or verified false-positive
   suppression — is logged in [SECURITY_FINDINGS_LOG.md](SECURITY_FINDINGS_LOG.md).

**Secrets:** set `SECRET_KEY` in *Settings → CI/CD → Variables* (masked +
protected) for real deployments; `ui-test` uses a separate
`CI_UI_TEST_SECRET_KEY` variable since it must also run on unprotected
feature-branch pipelines. Never commit `.env`.

---

## Architecture notes

- **Database** — `app/db.py` defines the full SQLite schema (users, listings,
  offers, transactions, reviews, reports) shared by every blueprint; there is
  no ORM, so queries use `sqlite3` directly with `?`/named placeholders.
  `seed_dev.py` seeds a consistent demo dataset for local development (see
  "How the team shares data" above).
- **Auth** — session-based (`session['user_id']`) for the server-rendered
  pages, plus a parallel JWT flow (`app/auth/jwt_utils.py`, `/api/auth/login`
  and `/api/auth/logout`) for the profile-update API. Both are wired through
  the single app factory in `app/__init__.py`, which registers every
  blueprint exactly once.
- **Admin pages** — enforce access control on the route itself, not by hiding
  a nav link, so a suspended or non-admin session is refused server-side
  regardless of what the client renders.

See [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md) for the full per-story
checklist (code, tests, pipeline, version control) every merge is held to.
