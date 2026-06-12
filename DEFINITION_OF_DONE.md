# Definition of Done (DoD) — Team 5, SwapLah

A user story / task is **Done** only when every box below is checked. Reference
this document in every sprint review.

---

## 1. Code

- [ ] Code implements all Acceptance Criteria of the story
- [ ] All FE ↔ BE communication goes through the REST API (no direct DB calls from templates)
- [ ] SQL is parameterized (no string-built queries)
- [ ] No secrets/credentials hardcoded; config read from `.env` (gitignored)
- [ ] Functions ≤ 40 lines and cyclomatic complexity ≤ 10
- [ ] `pylint app --rcfile=setup.cfg` scores **≥ 7.0**

## 2. Tests

- [ ] Unit tests added for new logic; coverage of own logic **≥ 60%**
- [ ] Every new API endpoint has **≥ 1 positive and ≥ 1 negative** test
- [ ] ≥ 1 Selenium UI test per new user-facing flow
- [ ] Tests are isolated (each creates and destroys its own data)
- [ ] Test functions named after the wiki test-case IDs
- [ ] `pytest` passes locally with zero failures

## 3. Pipeline (GitLab CI)

- [ ] Branch pushed; pipeline runs and **all stages pass** (lint, test, security)
- [ ] No pipeline stage skipped or bypassed
- [ ] Security scan (SAST + Secret Detection) ran; critical/high findings addressed

## 4. Version control

- [ ] Work done on a feature branch (`feat/<epic>-<stories>`), never committed to `main`
- [ ] Commits are small, incremental, and conventional
      (e.g. `feat(reviews): add GET /api/users/<id>/reviews (US-09)`)
- [ ] Commit messages reference the story / issue ID
- [ ] Merge to `main` only via Merge Request

## 5. Merge Request

- [ ] MR opened with a descriptive title + body, Sprint + epic labels applied
- [ ] MR passes the full pipeline before merge is allowed
- [ ] At least one teammate reviewed and approved
- [ ] No unresolved schema/auth integration TODOs (see README → Integration notes)

## 6. Documentation & AI log

- [ ] README / relevant docs updated for the change
- [ ] AI usage logged in `AI/<studentid>_AI_LOG.md`
      (date, tool, prompt, what was kept/changed and why)
- [ ] Author can explain every line of the change (Week 17 Q&A readiness)

---

### Merge-safety checklist (run before approving any MR into `main`)

- [ ] Database schema changes do not silently shadow another epic's table
      (no conflicting `CREATE TABLE IF NOT EXISTS` for the same table)
- [ ] Only one `create_app()` exists; each blueprint registered exactly once
- [ ] Shared files (`requirements.txt`, `setup.cfg`, `.gitignore`, `.gitlab-ci.yml`)
      were **merged**, not overwritten
- [ ] `pytest` and `pylint` both green on the merge result, not just the branch
