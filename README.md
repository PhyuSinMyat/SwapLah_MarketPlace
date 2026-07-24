# SwapLah — Student Co-op Marketplace

A web-based marketplace where NYP students buy, sell, and swap pre-owned items
(textbooks, lab equipment, electronics). Built for IT2112 (26S1), Team 5.

> **Sprint Status:** Sprints 1–4 in progress across all epics (Auth, Listings,
> Offers & Transactions, Reviews & Trust, Admin & Reports). Latest full-suite
> run: 719 passing tests, 6 skipped, ~94% coverage.

---

## Tech stack

| Layer | Choice |
|-------|--------|
| Backend | Python 3.11 + Flask 3.0 |
| Database | SQLite |
| Frontend | HTML5 + Bootstrap 5 |
| FE ↔ BE | REST API (JSON) |
| Tests | pytest, pytest-cov, Selenium |
| CI/CD | GitLab pipeline (lint → test → security) |

---

## Project structure

```
.
├── app/                      Application code
│   ├── __init__.py           Flask app factory (registers blueprints)
│   ├── core.py               Shared routes — GET /api/health
│   ├── db.py                 DB connection helpers + schema init
│   ├── auth/                 Auth & Profile epic (US-01/04)
│   ├── listings/             Listings epic (US-06/07)
│   ├── offers/               Offers & Transactions epic (US-02/03/12/13/22/23/33/43)
│   ├── reviews/              Reviews & Trust epic (US-09/10/19/20/29/30/39/40/49/50)
│   ├── admin/                Admin Management epic (US-08)
│   ├── reports/              Reports epic (US-05/15/18)
│   ├── templates/            Jinja2 templates (base.html, auth/, dashboard.html, reviews/)
│   └── static/               CSS + shared client-side JS (auth.js)
├── tests/
│   ├── unit/                 Pure-logic unit tests
│   ├── api/                  Endpoint tests (positive + negative)
│   └── ui/                   Selenium UI tests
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

## Testing

```bash
pytest                         # full suite + coverage report
pytest tests/unit              # unit tests only
pytest tests/api               # API tests only
pylint app --rcfile=setup.cfg  # code quality (must score >= 7.0)
```

Coverage target: ≥ 60% of application logic (current: ~94%).
Test functions are named after wiki test-case IDs for traceability
(e.g. `test_tc_rev_001_buyer_reviews_seller`).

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

### Listings (US-06, US-07)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/listings` | required | US-06 — Create a new listing |
| PUT | `/api/listings/<id>` | required | US-07 — Edit own listing |
| GET | `/api/listings` | public | View all active listings |
| GET | `/api/listings/<id>` | public | View single listing details |

### Offers & Transactions (US-02, US-03, US-12, US-13, US-22, US-23, US-33, US-43)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/offers` | required | US-02/03 — Submit price or swap offer |
| GET | `/api/offers/listing/<id>` | required | US-12 — View pending offers (seller only) |
| PUT | `/api/offers/<id>/accept` | required | US-13 — Accept offer + auto-reject others |
| PUT | `/api/offers/<id>/reject` | required | US-22 — Reject a single pending offer |
| GET | `/api/offers/mine` | required | US-22/US-33 — View own submitted offers (buyer); aliased at `/api/offers/my` |
| GET | `/api/transactions` | required | US-23 — View own transaction history (buyer or seller) |
| GET | `/api/transactions/<id>` | required | US-43 — View a single transaction's status (404 if not a participant) |

### Offers & Transactions pages (server-rendered)
| Method | Route | Auth | Description |
|--------|-------|------|-------------|
| GET | `/listings/<id>` | session | Listing detail — hosts the Make Offer modal (US-02/03) and, for the owner, the Manage Offers accept/reject panel (US-12/13/22) |
| GET | `/offers/mine` | session | US-22/US-33 — My Offers page; aliased at `/my-offers` |
| GET | `/transactions` | session | US-23/US-43 — Transaction history page, including status per row |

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

### Admin Management (US-08)
| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/admin/users` | admin | US-08 — List all users |
| POST | `/api/admin/users/<id>/suspend` | admin | US-08 — Suspend a user |
| POST | `/api/admin/users/<id>/reinstate` | admin | US-08 — Reinstate a user |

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

Defined in [`.gitlab-ci.yml`](.gitlab-ci.yml). Stages:

1. **lint** — `pylint` (build fails below score 7.0)
2. **test** — `unit-test`, `api-test`, `ui-test`, and a combined `coverage` job
3. **security** — GitLab SAST + Secret Detection

**Secrets:** set `SECRET_KEY` in *Settings → CI/CD → Variables* (masked + protected).
Never commit `.env`.

---

## Integration notes

This scaffold runs standalone. Before another epic merges to `main`:

- **Database schema** — `app/db.py` and `seed_dev.py` define minimal `users` and
  `transactions` tables so the app runs alone. The owners of auth (users) and
  offers/transactions are the source of truth for those tables; reconcile column
  names before merging so the reviews queries (`users.id`, `users.display_name`,
  `transactions.status = 'ACCEPTED'`) still resolve.
- **Auth** — review routes read `session['user_id']`. Confirm the real session key
  and login endpoint, then update `app/reviews/routes.py` and `tests/conftest.py`
  together.
- **App factory** — when combining factories, keep one `create_app()` and ensure
  each blueprint is registered exactly once.

See [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md) for the merge checklist.
