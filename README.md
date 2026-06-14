# SwapLah — Student Co-op Marketplace

A web-based marketplace where NYP students buy, sell, and swap pre-owned items
(textbooks, lab equipment, electronics). Built for IT2112 (26S1), Team 5.

> **This repository** currently contains the foundational scaffold and the
> **Reviews & Trust** epic (owned by Anson, 241368J). Teammates branch off `main`
> to add their epics. See [Integration notes](#integration-notes) before merging.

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
│   ├── reviews/              Reviews & Trust epic (US-09/10/19/20)
│   │   ├── routes.py
│   │   └── utils.py
│   └── templates/reviews/    Jinja2 templates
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

# 4. (Optional) seed local dev data
python seed_dev.py

# 5. Run the dev server
python run.py                 # http://localhost:5000
```

Quick check the server is up: `GET http://localhost:5000/api/health` → `{"status": "ok"}`.

---

## Testing

```bash
pytest                         # full suite + coverage report
pytest tests/unit              # unit tests only
pytest tests/api               # API tests only
pylint app --rcfile=setup.cfg  # code quality (must score >= 7.0)
```

Coverage target: ≥ 60% of application logic (current: ~97%).
Test functions are named after wiki test-case IDs for traceability
(e.g. `test_tc_rev_001_buyer_reviews_seller`).

---

## API endpoints (this repo)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/health` | public | Health check → `{"status":"ok"}` |
| GET | `/api/users/<id>/reviews` | required | Reviews + overall average/count (`?sort=`, `?rating=` filter the list) |
| POST | `/api/reviews` | required | Submit a review for an ACCEPTED transaction |
| GET | `/users/<id>/profile` | required (page) | Seller profile page (supports `?sort=`, `?rating=`) |
| GET | `/api/admin/reports` | admin | US-05 — list all reports |
| POST | `/api/admin/reports/<id>/remove` | admin | US-05 — remove listing (`status='removed'`) + resolve |
| POST | `/api/admin/reports/<id>/dismiss` | admin | US-05 — resolve report, keep listing |
| GET | `/api/admin/users` | admin | US-08 — list all users |
| POST | `/api/admin/users/<id>/suspend` | admin | US-08 — suspend a non-admin user |
| POST | `/api/admin/users/<id>/reinstate` | admin | US-08 — reinstate a suspended user |
| POST | `/api/reports` | required | US-15 — report an inappropriate listing |
| GET | `/api/reports/me` | required | US-18 — view your own submitted reports |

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
