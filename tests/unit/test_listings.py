"""Unit tests for listing validation functions — US-06, US-07, US-11, US-12, US-27, US-28."""
import pytest
from app.utils.validators import validate_listing, validate_sort, VALID_SORT_OPTIONS
from app.models import CATEGORIES, CONDITIONS


# ── US-06 / US-07: validate_listing_fields ────────────────────────────────

def test_validate_listing_all_fields_present():
    """TC-LIST-009: validate_listing with all fields returns no errors."""
    data = {
        "title": "Python Textbook",
        "description": "Good condition",
        "price": "15.00",
        "category": "Textbooks",
        "condition": "Good",
    }
    errors = validate_listing(data)
    assert errors == []


def test_validate_listing_missing_title():
    """TC-LIST-010: validate_listing with missing title returns error."""
    data = {
        "title": "",
        "description": "Good condition",
        "price": "15.00",
        "category": "Textbooks",
        "condition": "Good",
    }
    errors = validate_listing(data)
    assert any("title" in e for e in errors)


def test_validate_listing_missing_description():
    """Missing description returns error."""
    data = {
        "title": "Python Textbook",
        "description": "",
        "price": "15.00",
        "category": "Textbooks",
        "condition": "Good",
    }
    errors = validate_listing(data)
    assert any("description" in e for e in errors)


def test_validate_listing_missing_price():
    """Missing price returns error."""
    data = {
        "title": "Python Textbook",
        "description": "Good condition",
        "price": "",
        "category": "Textbooks",
        "condition": "Good",
    }
    errors = validate_listing(data)
    assert any("price" in e for e in errors)


def test_validate_listing_missing_category():
    """TC-LIST-015: Missing category returns error."""
    data = {
        "title": "Python Textbook",
        "description": "Good condition",
        "price": "15.00",
        "category": "",
        "condition": "Good",
    }
    errors = validate_listing(data)
    assert any("category" in e for e in errors)


# ── US-06: validate_category ──────────────────────────────────────────────

def test_validate_category_valid():
    """TC-LIST-011: Valid category returns no error."""
    data = {
        "title": "T", "description": "D", "price": "10",
        "category": "Textbooks", "condition": "New",
    }
    errors = validate_listing(data)
    assert errors == []


def test_validate_category_invalid():
    """TC-LIST-012: Invalid category returns error."""
    data = {
        "title": "T", "description": "D", "price": "10",
        "category": "Furniture", "condition": "New",
    }
    errors = validate_listing(data)
    assert any("category" in e.lower() or "Invalid" in e for e in errors)


def test_all_valid_categories_accepted():
    """All valid categories pass validation."""
    for cat in CATEGORIES:
        data = {
            "title": "T", "description": "D", "price": "10",
            "category": cat, "condition": "New",
        }
        errors = validate_listing(data)
        assert errors == [], f"Category {cat} should be valid"


# ── US-06: validate_condition ─────────────────────────────────────────────

def test_validate_condition_valid():
    """TC-LIST-013: Valid condition returns no error."""
    data = {
        "title": "T", "description": "D", "price": "10",
        "category": "Textbooks", "condition": "New",
    }
    errors = validate_listing(data)
    assert errors == []


def test_validate_condition_invalid():
    """TC-LIST-014: Invalid condition returns error."""
    data = {
        "title": "T", "description": "D", "price": "10",
        "category": "Textbooks", "condition": "Broken",
    }
    errors = validate_listing(data)
    assert any("condition" in e.lower() or "Invalid" in e for e in errors)


def test_all_valid_conditions_accepted():
    """All valid conditions pass validation."""
    for cond in CONDITIONS:
        data = {
            "title": "T", "description": "D", "price": "10",
            "category": "Textbooks", "condition": cond,
        }
        errors = validate_listing(data)
        assert errors == [], f"Condition {cond} should be valid"


# ── US-27: validate_sort ──────────────────────────────────────────────────

def test_validate_sort_price_asc():
    """TC-SORT-011: price_asc is a valid sort value."""
    assert validate_sort("price_asc") is None


def test_validate_sort_price_desc():
    """TC-SORT-011: price_desc is a valid sort value."""
    assert validate_sort("price_desc") is None


def test_validate_sort_date_desc():
    """TC-SORT-011: date_desc is a valid sort value."""
    assert validate_sort("date_desc") is None


def test_validate_sort_invalid():
    """TC-SORT-012: Invalid sort value returns error string."""
    result = validate_sort("invalid_sort")
    assert result is not None
    assert "Invalid" in result


def test_validate_sort_none():
    """Empty sort value returns no error."""
    assert validate_sort("") is None
    assert validate_sort(None) is None


def test_all_valid_sort_options_accepted():
    """All valid sort options pass validation."""
    for sort in VALID_SORT_OPTIONS:
        assert validate_sort(sort) is None, f"Sort {sort} should be valid"