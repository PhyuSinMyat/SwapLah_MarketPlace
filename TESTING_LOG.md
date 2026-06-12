# Testing Log — Admin epic (US-05, US-08)

**Branch:** `feat/admin` (off the real `origin/main`)
**Test run:** 2026-06-13
**Framework:** pytest 8.2.2 · pytest-cov 5.0.0 · Python 3.14.4 (Windows)
**Lint:** `pylint app --rcfile=setup.cfg`

## Result summary

| Metric | Value |
|--------|-------|
| Total tests passed | **210** (180 existing team suite + **30 new admin epic**) |
| Tests failed | 0 |
| UI (Selenium) | 2 skipped (no headless Chrome locally; stage still runs) |
| Coverage (app) | **96%** (DoD ≥ 60%); `app/admin` **100%** |
| pylint (app) | **9.97/10** (gate ≥ 7.0); `app/admin` alone **10.00/10** |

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
