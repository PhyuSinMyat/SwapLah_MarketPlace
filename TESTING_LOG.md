# Testing Log — Admin + Reporting epics (US-05, US-08, US-15, US-18)

**Branches:** `feat/admin` (Sprint 1: US-05/08) → `feat/reports-us15-us18`
(Sprint 2: US-15/18, stacked on Sprint 1) — both off the real `origin/main`.
**Test run:** 2026-06-13
**Framework:** pytest 8.2.2 · pytest-cov 5.0.0 · Python 3.14.4 (Windows)
**Lint:** `pylint app --rcfile=setup.cfg`

## Result summary (Sprint 2 — rebased onto current main, after Sprint 1 merged)

Sprint 1 (US-05/08) is now merged into `main` (commit 3dae6c7). This branch
(`feat/reports-us15-us18`) was rebased onto the current `main`, so it adds ONLY
the reporting epic on top of the whole team's latest work.

| Metric | Value |
|--------|-------|
| Total tests passed | **275** (252 current-main team suite + **23 new reporting**) |
| Tests failed | 0 |
| UI (Selenium) | skipped (no headless Chrome locally; stage still runs) |
| Coverage (app) | **96%** (DoD ≥ 60%); `app/reports` **100%** |
| pylint (app) | **10.00/10** (gate ≥ 7.0) |

> The 252 current-main tests (auth, listings, offers incl. sprint-2, reviews,
> admin) pass unchanged; the reporting epic is purely additive — it touches no
> teammate code, so merging it cannot break their work.

**Status:** ✅ ALL PASS. The existing auth/offers/listings/reviews suites are
unaffected by the migration, the `admin_bp` registration, and the one-line
`login()` change. The 2 pylint warnings pre-exist on `main`
(`db.py:34`, `listings/validators.py:96`) and are not introduced by this epic.

## Acceptance-criteria coverage

### US-05 — Admin Review Reports (`/api/admin/reports`)

| AC | Description | Test | Result |
|----|-------------|------|--------|
| AC1 | All reports listed with required fields | `test_us05_ac1_all_reports_listed` | ✅ |
| AC2 | Remove → listing 'removed' + report RESOLVED | `test_us05_ac2_remove_sets_removed_and_resolved` | ✅ |
| AC2 | Remove missing report → 404 (negative) | `test_us05_ac2_remove_missing_report_404` | ✅ |
| AC3 | Removed listing hidden from public browse | `test_us05_ac3_removed_listing_hidden_from_browse` | ✅ |
| AC4 | Dismiss resolves, keeps listing active | `test_us05_ac4_dismiss_resolves_keeps_listing` | ✅ |
| AC4 | Dismissed listing still browsable | `test_us05_ac4_dismissed_listing_still_in_browse` | ✅ |
| AC4 | Dismiss missing report → 404 (negative) | `test_us05_ac4_dismiss_missing_report_404` | ✅ |
| AC5 | Empty reports list when none | `test_us05_ac5_empty_reports_list` | ✅ |
| AC6 | Non-admin list blocked (403) | `test_us05_ac6_non_admin_list_blocked` | ✅ |
| AC6 | Non-admin cannot remove (403) | `test_us05_ac6_non_admin_cannot_remove` | ✅ |
| AC7 | Unauthenticated blocked (401) | `test_us05_ac7_unauthenticated_blocked` | ✅ |
| — | Remove targets only the reported listing | `test_us05_remove_targets_only_reported_listing` | ✅ |
| — | Resolved report cannot be removed (409) | `test_us05_resolved_report_cannot_be_removed_409` | ✅ |
| — | Report cannot be actioned twice (409) | `test_us05_report_cannot_be_actioned_twice_409` | ✅ |
| — | Dismiss a resolved report (409) | `test_us05_dismiss_resolved_report_409` | ✅ |

### US-08 — Admin Suspend User (`/api/admin/users`)

| AC | Description | Test | Result |
|----|-------------|------|--------|
| AC1 | All users listed with required fields | `test_us08_ac1_all_users_listed` | ✅ |
| AC2 | Admin suspends a user (admin unaffected) | `test_us08_ac2_admin_suspends_user` | ✅ |
| AC2 | Suspend missing user → 404 (negative) | `test_us08_ac2_suspend_missing_user_404` | ✅ |
| AC3 | Suspended user cannot log in (403 + message) | `test_us08_ac3_suspended_user_cannot_log_in` | ✅ |
| AC3 | Active user with same password can log in | `test_us08_ac3_active_user_can_still_log_in` | ✅ |
| AC4 | Admin reinstates a user | `test_us08_ac4_admin_reinstates_user` | ✅ |
| AC4 | Reinstated user can log in | `test_us08_ac4_reinstated_user_can_log_in` | ✅ |
| AC4 | Reinstate missing user → 404 (negative) | `test_us08_ac4_reinstate_missing_user_404` | ✅ |
| AC5 | Admin cannot suspend an admin (403 + message) | `test_us08_ac5_admin_cannot_suspend_admin` | ✅ |
| AC6 | Suspended user blocked next request (401) | `test_us08_ac6_suspended_user_blocked_next_request` | ✅ |
| AC7 | Non-admin access blocked (403) | `test_us08_ac7_non_admin_access_blocked` | ✅ |
| — | suspend/reinstate target only one user | `test_us08_suspend_reinstate_target_only_one_user` | ✅ |

### US-15 — Report Inappropriate Listings (`POST /api/reports`)

| AC | Description | Test | Result |
|----|-------------|------|--------|
| AC1 | Valid submission → 201, linked, PENDING | `test_us15_ac1_valid_report_returns_201` | ✅ |
| AC1 | Report persisted + linked to reporter/listing | `test_us15_ac1_report_persisted_and_linked` | ✅ |
| AC2 | Report appears in admin queue as PENDING | `test_us15_ac2_report_appears_in_admin_queue` | ✅ |
| AC3 | Missing reason → 400 (name in error) | `test_us15_ac3_missing_reason_returns_400` | ✅ |
| AC3 | Missing listing_id → 400 | `test_us15_ac3_missing_listing_id_returns_400` | ✅ |
| AC3 | No report created on validation failure | `test_us15_ac3_no_report_created_on_validation_failure` | ✅ |
| AC4 | Non-existent listing → 404 "Listing not found." | `test_us15_ac4_nonexistent_listing_returns_404` | ✅ |
| AC4 | No report saved for non-existent listing | `test_us15_ac4_no_report_for_nonexistent_listing` | ✅ |
| AC4 | Non-numeric listing_id → 404 (negative) | `test_us15_ac4_non_numeric_listing_id_returns_404` | ✅ |
| AC5 | Invalid reason → 400 (exact message) | `test_us15_ac5_invalid_reason_returns_400` | ✅ |
| AC6 | Cannot report own listing → 403 (exact message) | `test_us15_ac6_cannot_report_own_listing` | ✅ |
| AC7 | Unauthenticated → 401, no report created | `test_us15_ac7_unauthenticated_returns_401` | ✅ |

### US-18 — View My Submitted Reports (`GET /api/reports/me`)

| AC | Description | Test | Result |
|----|-------------|------|--------|
| AC1 | Retrieves own reports → 200 | `test_us18_ac1_user_retrieves_own_reports` | ✅ |
| AC1 | All required fields present | `test_us18_ac1_required_fields_present` | ✅ |
| AC2 | Empty state with exact message | `test_us18_ac2_empty_state` | ✅ |
| AC3 | RESOLVED status reflected | `test_us18_ac3_resolved_status_reflected` | ✅ |
| AC3 | PENDING status reflected | `test_us18_ac3_pending_status_reflected` | ✅ |
| AC4 | Cross-user isolation (only own reports) | `test_us18_ac4_other_users_reports_not_returned` | ✅ |
| AC5 | Sorted by submitted_at descending | `test_us18_ac5_reports_sorted_descending` | ✅ |
| AC6 | Unauthenticated → 401 | `test_us18_ac6_unauthenticated_returns_401` | ✅ |
| AC6 | No report data when unauthenticated | `test_us18_ac6_no_report_data_when_unauthenticated` | ✅ |

### Unit — reporting helpers (`app/reports/routes.py`)

`test_serialize_report_shape_and_values`, `test_whitelist_contains_expected_reasons` — ✅.

### Unit — pure helpers (`app/admin/utils.py`)

`test_serialize_report_shape_and_values`,
`test_serialize_user_hides_secrets_and_coerces_is_admin`,
`test_serialize_user_is_admin_false_for_zero` — all ✅.

### UI — Selenium (`tests/ui/test_admin_dashboards.py`)

2 stubs (reports/users dashboards), `@pytest.mark.skip` until the admin frontend
+ a seeded dev server exist — mirrors the reviews UI-test pattern.

## Commands

```bash
pytest tests/unit tests/api -q                 # full suite + coverage
pylint app --rcfile=setup.cfg                  # 9.97/10 (gate >= 7.0)
```

## Notes

- Tests are isolated: each seeds and destroys its own in-memory SQLite DB
  (shared-cache URI; see `tests/conftest.py`).
- US-05 'remove' integrates with the Listings epic: it sets
  `listings.status='removed'`, which Shafiya's `GET /api/listings`
  (`status='active'`) hides — verified by `test_us05_ac3_*`.
- US-08 AC3 is enforced in `app/auth/routes.py` `login()` (a change to
  Bhargavi's file — to be confirmed with her at MR review).
- An adversarial multi-agent review hardened the report state machine
  (PENDING→RESOLVED one-way, 409 otherwise) and the destructive-UPDATE tests.
