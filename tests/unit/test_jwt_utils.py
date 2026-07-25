"""Unit tests for parse_bearer_token in app/auth/jwt_utils.py.

Pure-function tests — no Flask request context needed. Extracted from
_extract_bearer_token(), which read request.headers directly.
"""

from app.auth.jwt_utils import parse_bearer_token


def test_parses_token_from_valid_bearer_header():
    assert parse_bearer_token('Bearer abc123') == 'abc123'


def test_strips_surrounding_whitespace_from_token():
    assert parse_bearer_token('Bearer   abc123  ') == 'abc123'


def test_rejects_missing_bearer_prefix():
    assert parse_bearer_token('abc123') is None


def test_rejects_empty_header():
    assert parse_bearer_token('') is None
    assert parse_bearer_token(None) is None


def test_rejects_bearer_prefix_with_no_token():
    assert parse_bearer_token('Bearer ') is None
    assert parse_bearer_token('Bearer    ') is None


def test_case_sensitive_bearer_prefix():
    assert parse_bearer_token('bearer abc123') is None
