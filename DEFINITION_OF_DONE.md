# Definition of Done — SwapLah (IT2112 · 26S1)

This Definition of Done (DoD) applies to **every user story** across all sprints.
A user story is only considered **Done** when every item below is satisfied.
Partial completion does not count as Done.

---

## 1. Acceptance Criteria
- [ ] All Given/When/Then acceptance criteria defined in the user story pass
- [ ] Both happy path and negative/edge case scenarios have been verified
- [ ] No acceptance criterion is left untested or skipped

---

## 2. Code Quality
- [ ] All new Python code passes pylint with a score ≥ 7.0
- [ ] No function exceeds 40 lines
- [ ] Cyclomatic complexity per function does not exceed 10
- [ ] Code follows the project's agreed naming and structure conventions
- [ ] No commented-out or dead code is committed
- [ ] `.gitignore` is configured — no build artefacts, `.env`, or cache files committed

---

## 3. Security
- [ ] Passwords are stored as hashes — never in plaintext
- [ ] No secrets or credentials are hardcoded in source code
- [ ] All secrets are loaded via environment variables from a `.env` file
- [ ] Session tokens expire after 30 minutes of inactivity
- [ ] Role-based access control is enforced server-side for all protected routes
- [ ] Session cookies are flagged HttpOnly and SameSite=Lax

---

## 4. Testing
- [ ] Unit tests are written for all new application logic functions
- [ ] Unit test coverage for new code is ≥ 60%
- [ ] At least one positive and one negative API test case exists for every new endpoint
- [ ] All new and existing tests pass with no failures
- [ ] UI test updated or added if the story involves a user-facing flow

---

## 5. CI/CD Pipeline
- [ ] The feature branch pipeline passes all stages:
  - `lint` — pylint score ≥ 7.0, zero violations
  - `unit-test` — all unit tests pass, coverage ≥ 60%
  - `api-test` — all API tests pass
  - `ui-test` — all Selenium UI tests pass
  - `sast` — no new critical or high severity findings
  - `secret-detection` — no secrets detected in the commit
- [ ] Build does not pass if any pipeline stage fails
- [ ] All secrets used in the pipeline are stored as GitLab CI/CD variables — not hardcoded in `.gitlab-ci.yml`

---

## 6. Version Control
- [ ] All work is developed on a feature branch — nothing committed directly to `main`
- [ ] Feature branch follows the agreed naming convention (e.g. `feature/US-XX-short-description`)
- [ ] All commits have clear, descriptive messages that reference the user story (e.g. `feat(US-02): add session expiry enforcement`)
- [ ] A Merge Request (MR) is created with a description summarising what was changed and why
- [ ] The MR is reviewed and approved before merging to `main`
- [ ] The full CI/CD pipeline passes on the MR before it is merged

---

## 7. Documentation
- [ ] `README.md` is updated if the story introduces a new feature, endpoint, or setup step
- [ ] `.env.example` is updated if new environment variables are introduced
- [ ] AI usage for this story is logged in `AI/<student_id>_AI_LOG.md` with date, tool, prompt, and changes made

---

## 8. Story Closure
- [ ] The user story issue in GitLab is updated to reflect completion
- [ ] Story status is set to **Closed** in GitLab
- [ ] Story points are confirmed and match the original estimate (or a note is added if re-estimated)

---

## Reference

This DoD is referenced in every sprint milestone and must be satisfied before
any user story is moved to Done on the GitLab board.
Agreed by the team at the start of Sprint 1 and applies to all subsequent sprints.