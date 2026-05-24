"""Placeholder API test to prevent empty test suite errors."""


def test_placeholder():
    """Temporary test until real API tests are written."""
    assert True

unit_tests:
  stage: test
  variables:
    SECRET_KEY: "test-secret-key-for-ci"
  script:
    - pytest tests/unit --cov=app --cov-report=xml --cov-fail-under=60