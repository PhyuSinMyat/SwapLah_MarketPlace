Definition of Done — SwapLah (IT2112 · 26S1)

This Definition of Done (DoD) applies to every user story across all sprints. A user story is only considered Done when every item below is satisfied. Partial completion does not count as Done.

1. Acceptance Criteria
- [ ]  All Given/When/Then acceptance criteria defined in the user story pass
- [ ]  Both happy path and negative/edge case scenarios have been verified
- [ ]  No acceptance criterion is left untested or skipped

2. Code Quality
- [ ] All new Python code passes pylint with a score ≥ 7.0
- [ ]  No function exceeds 40 lines
- [ ]  Cyclomatic complexity per function does not exceed 10
- [ ]  Code follows the project's agreed naming and structure conventions
- [ ]  No commented-out dead code is committed

3. Testing
- [ ]  Unit tests are written for all business logic
- [ ]  Integration/API tests are written for all endpoints
- [ ]  UI/Selenium tests are written where applicable
- [ ]  All automated tests pass locally
- [ ]  GitLab CI pipeline passes successfully
- [ ]  Overall test coverage is ≥ 60%

4. Security
- [ ]  Input validation is implemented for all user inputs
- [ ]  Authentication and authorization checks are enforced where required
- [ ]  Sensitive data is not hard-coded
- [ ]  No known security vulnerabilities are introduced

5. Documentation
- [ ]  User story contains updated acceptance criteria
- [ ]  Test cases are documented
- [ ]  Wiki page is updated with implementation details
- [ ]  API changes are documented where applicable

6. Version Control
- [ ]  Work is completed in a feature branch
- [ ]  Meaningful commit messages are used
- [ ]  Merge Request has been created
- [ ]  At least one team member has reviewed the code
- [ ]  Merge conflicts have been resolved

7. User Experience
- [ ]  Error messages are clear and user-friendly
- [ ]  Validation messages are displayed correctly
- [ ]  UI behaves consistently across supported workflows
- [ ]  No critical usability issues remain

8. Deployment Readiness
- [ ]  Application runs successfully in the test environment
- [ ]  Database changes are applied successfully
- [ ]  No critical bugs remain open
- [ ]  Product Owner / Client acceptance has been obtained (if applicable)
- [ ] Final Checklist


A user story may only be moved to Done when:

 - [ ] Acceptance criteria passed
- [ ]  Code reviewed
- [ ]  Tests passed
- [ ]  Coverage requirement met
- [ ]  CI pipeline passed
- [ ]  Documentation updated


Definition of Done Status: Done / Not Done

This DoD is referenced in every sprint milestone and must be satisfied before
any user story is moved to Done on the GitLab board.
Agreed by the team at the start of Sprint 1 and applies to all subsequent sprints.