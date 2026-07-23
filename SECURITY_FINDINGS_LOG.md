# Security Findings Log — SwapLah

One row per SAST / Secret Detection / Dependency Scanning finding that ever
reached Critical or High severity in the `security_gate` CI job. Purpose:
give a single place to verify the rubric's "all critical and high findings
are remediated" without reconstructing the story from pipeline history,
commit messages, and code comments separately.

Every team member should append a row here when `security_gate` blocks a
pipeline on their branch — whether the fix is a real code change or a
documented false-positive suppression.

## Column guide

- **Status** — `Fixed` (the underlying issue was corrected) or `Suppressed —
  false positive` (verified safe; a `# nosemgrep`/equivalent marker was added
  with a justification comment at the flagged line).
- **Rule ID** — the `identifiers[].value` from the GitLab security report
  (e.g. a `semgrep_id`). Recorded as `(not captured)` for findings triaged
  before `scripts/check_security_reports.py` was updated to print it.
- **Commit** — the commit that resolved this row, for traceability.

## Findings

| Date | Source | Severity | Rule ID | File:Line | Status | Justification | Commit |
|------|--------|----------|---------|-----------|--------|----------------|--------|
| 2026-07-23 | SAST | High | (not captured) | `app/listings/routes.py:335` (was :332 before nearby edits) | Suppressed — false positive | `query` is `LISTINGS_SELECT_QUERY`, built only from named bind params (`:category`/`:condition`/`:search`) in `LISTINGS_BASE_FILTER` — no interpolated user input reaches the SQL string | `47265c8` |
| 2026-07-23 | SAST | High | (not captured) | `app/listings/routes.py:340` (was :337) | Suppressed — false positive | `LISTINGS_COUNT_QUERY` — same static bind-param construction as above | `47265c8` |
| 2026-07-23 | SAST | High | (not captured) | `app/listings/routes.py:347` (was :343, marker later moved to the call-start line — see `8df6f88`) | Suppressed — false positive | Concatenation only joins two static literals (`LISTINGS_SELECT_QUERY` + a literal `LIMIT`/`OFFSET` clause); `:limit`/`:offset` are still bound params | `47265c8`, marker position fixed in `8df6f88` |
| 2026-07-23 | SAST | High | (not captured) | `app/reviews/routes.py:97` (was :94) | Suppressed — false positive | `base` is built only from static literal fragments appended via `+=`; `rating`/`sort` are never interpolated into the string — they're bound via `?` placeholders | `47265c8` |
| 2026-07-23 | SAST | High | `python_flask_rule-flask-tainted-sql-string` | `app/admin/routes.py:106,115,119,132,141,216,224,237,243` | Suppressed — false positive (per-line `# nosemgrep`) | Rule flags any Flask-request value reaching `db.execute()` regardless of whether it lands in the query text or the params tuple. All 9 sites checked individually: literal SQL with `?` placeholders, tainted value only in the params tuple (e.g. `db.execute('UPDATE users SET account_status = ? WHERE id = ?', (status, user_id))`) | `a2ca4a6` |
| 2026-07-23 | SAST | High | `python_flask_rule-flask-tainted-sql-string` | `app/auth/routes.py:129,198,336,367` | Suppressed — false positive (per-line `# nosemgrep`) | Same shape: `db.execute('SELECT ... WHERE email = ?', (email,))` and similar — `email`/`target_user_id` only ever bound as params | `a2ca4a6` |
| 2026-07-23 | SAST | High | `python_flask_rule-flask-tainted-sql-string` | `app/listings/routes.py:193,375,476,516,526` | Suppressed — false positive (per-line `# nosemgrep`) | Same shape, including the `:listing_id`-style named-param variant at :526 — `listing_id` only ever bound as a param | `a2ca4a6` |
| 2026-07-23 | SAST | High | `python_flask_rule-flask-tainted-sql-string` | `app/reports/routes.py:130` | Suppressed — false positive (per-line `# nosemgrep`) | `INSERT INTO reports (...) VALUES (?, ?, ?, ?, ?)` — all 5 values (including `data['reason']` from the request body) bound as params | `a2ca4a6` |
| 2026-07-23 | SAST | High | `python_flask_rule-flask-tainted-sql-string` | `app/reviews/routes.py:166,251` | Suppressed — false positive (per-line `# nosemgrep`) | Same shape — `seller_id`/`data['rating']`/`data.get('comment')` only ever bound as params | `a2ca4a6` |
| 2026-07-23 | SAST | High | `python_flask_rule-flask-tainted-sql-string` | `app/reviews/routes.py:305` | Suppressed — false positive (per-line `# nosemgrep`) | New US-29 call site (flagged High on the `feat/reviews-us29-us30` MR security widget): `SELECT id, display_name FROM users WHERE id = ?` — `reviewee_id` only ever bound as a param, same shape as the sites above. (The widget's second High was the US-30-modified `seller_profile` line at :180; resolved by keeping the existing marker on the modified line when merging main into the branch) | `(pending push)` |

| 2026-07-23 | Dependency Scanning | High | CVE-2026-32597 | `requirements.txt` (PyJWT 2.9.0) | Fixed | PyJWT fails to validate the `crit` (Critical) Header Parameter (RFC 7515 §4.1.11) before 2.12.0 — real vulnerability in the library, not a false positive. Fixed by upgrading to PyJWT 2.13.0 (latest stable, includes this fix and the one below) | `(pending push)` |
| 2026-07-23 | Dependency Scanning | High | CVE-2026-48526 | `requirements.txt` (PyJWT 2.9.0) | Fixed | PyJWT accepts a JSON Web Key as the HMAC secret when verifying mixed asymmetric/HMAC algorithms, letting an attacker forge HS256 tokens using the public key — before 2.13.0. This codebase's own usage (`app/auth/jwt_utils.py`) was never exploitable via this path (always signs/verifies with a plain HMAC secret string and an explicit `algorithms=['HS256']` allow-list, never a JWK), but the dependency itself is still vulnerable and must be upgraded regardless. Fixed by upgrading to PyJWT 2.13.0; all 62 auth tests + full suite re-verified against the new version | `(pending push)` |

**Note on the two Dependency Scanning findings above:** unlike every SAST
finding in this log, these are genuine vulnerabilities in a third-party
library, not false positives — the remediation is an actual dependency
upgrade (`requirements.txt`), not a suppression comment. Versions confirmed
via web search against PyJWT's official changelog/release notes, not
guessed.

**Remediation:** first tried excluding `python_flask_rule-flask-tainted-sql-string`
pipeline-wide via `SAST_EXCLUDED_RULES` in `.gitlab-ci.yml` — one documented
decision instead of 21 scattered comments across 5 files not all owned by
me. A second pipeline run showed the identical 21 findings, unchanged,
proving this GitLab instance's consolidated semgrep-based SAST analyzer does
not honor `SAST_EXCLUDED_RULES` (that variable appears to only apply to the
older per-language analyzers GitLab has since replaced). Removed the dead
config (left a comment explaining why, so nobody re-tries the same dead
end) and switched to per-line `# nosemgrep: python_flask_rule-flask-tainted-sql-string`
markers at all 21 call sites instead — a mechanism already *proven* to work
in this exact pipeline (the first 4 findings, Entry 021, dropped out exactly
when those markers were added). Verified by reading the actual code at all
21 locations before adding any marker, not by pattern-matching alone. If the
team's query-building style ever changes (e.g. someone starts building SQL
text with f-strings/`.format()` instead of placeholders), re-check whether
these suppressions are still safe.
