"""Unit tests for app/listings/validators.py.

These tests cover pure validation helpers used by listing create/edit routes.
"""

from app.listings.validators import (
    VALID_CATEGORIES,
    VALID_CONDITIONS,
    SORT_CLAUSES,
    MAX_TITLE_LENGTH,
    MAX_DESCRIPTION_LENGTH,
    normalize_price,
    validate_category,
    validate_condition,
    validate_create,
    validate_edit,
    validate_sort,
)


VALID_CREATE = {
    'title': 'Python Textbook',
    'description': 'Good condition',
    'price': '15.00',
    'category': 'Textbooks',
    'condition': 'Good',
}


def test_validate_category_accepts_known_value():
    assert validate_category('Textbooks') is None


def test_validate_category_rejects_unknown_value():
    err = validate_category('Broken Category')
    assert err is not None
    for category in VALID_CATEGORIES:
        assert category in err


def test_validate_condition_accepts_known_value():
    assert validate_condition('New') is None


def test_validate_condition_rejects_unknown_value():
    err = validate_condition('Broken')
    assert err is not None
    for condition in VALID_CONDITIONS:
        assert condition in err


def test_normalize_price_valid_numeric_string():
    price, err = normalize_price('15.00')
    assert err is None
    assert price == 15.00


def test_normalize_price_rounds_to_2dp():
    price, err = normalize_price('15.239')
    assert err is None
    assert price == 15.24


def test_normalize_price_rejects_non_numeric():
    price, err = normalize_price('free')
    assert price is None
    assert err == 'price must be a positive number'


def test_normalize_price_rejects_bool():
    price, err = normalize_price(True)
    assert price is None
    assert err == 'price must be a positive number'


def test_normalize_price_rejects_negative():
    price, err = normalize_price(-5)
    assert price is None
    assert err == 'price must be a positive number'


def test_normalize_price_rejects_zero():
    price, err = normalize_price(0)
    assert price is None
    assert err == 'price must be a positive number'


def test_validate_create_valid_payload_returns_none():
    assert validate_create(VALID_CREATE, has_image=True) is None


def test_validate_create_requires_body():
    assert validate_create(None, has_image=True) == 'Request body is required'


def test_validate_create_requires_title():
    err = validate_create(dict(VALID_CREATE, title=''), has_image=True)
    assert err == 'title is required'


def test_validate_create_requires_image_flag():
    err = validate_create(VALID_CREATE, has_image=False)
    assert err == 'image is required'


def test_validate_create_rejects_invalid_category():
    err = validate_create(dict(VALID_CREATE, category='Invalid'), has_image=True)
    assert err is not None
    assert err.startswith('category must be one of:')


def test_validate_create_rejects_title_over_max_length():
    err = validate_create(dict(VALID_CREATE, title='x' * (MAX_TITLE_LENGTH + 1)), has_image=True)
    assert err == f'title must not exceed {MAX_TITLE_LENGTH} characters'


def test_validate_create_rejects_description_over_max_length():
    err = validate_create(
        dict(VALID_CREATE, description='x' * (MAX_DESCRIPTION_LENGTH + 1)), has_image=True
    )
    assert err == f'description must not exceed {MAX_DESCRIPTION_LENGTH} characters'


def test_validate_edit_requires_body():
    assert validate_edit(None) == 'Request body is required'


def test_validate_edit_requires_an_editable_field():
    assert validate_edit({'image': 'cannot-edit-here.jpg'}) == (
        'At least one field must be provided to update'
    )


def test_validate_edit_rejects_blank_provided_field():
    err = validate_edit({'title': '   '})
    assert err == 'title cannot be blank'


def test_validate_edit_rejects_none_provided_field():
    err = validate_edit({'title': None})
    assert err == 'title cannot be blank'


def test_validate_edit_rejects_title_over_max_length():
    err = validate_edit({'title': 'x' * (MAX_TITLE_LENGTH + 1)})
    assert err == f'title must not exceed {MAX_TITLE_LENGTH} characters'


def test_validate_edit_rejects_description_over_max_length():
    err = validate_edit({'description': 'x' * (MAX_DESCRIPTION_LENGTH + 1)})
    assert err == f'description must not exceed {MAX_DESCRIPTION_LENGTH} characters'


def test_validate_edit_rejects_non_string_price_type():
    # _normalize_price_type's non-None/non-str fallthrough (e.g. an int)
    # is passed straight to validate_price_type, which rejects it.
    err = validate_edit({'price_type': 123})
    assert err is not None
    assert err.startswith('price_type must be one of:')


def test_validate_edit_rejects_invalid_condition():
    err = validate_edit({'condition': 'Broken'})
    assert err is not None
    assert err.startswith('condition must be one of:')


def test_validate_edit_accepts_partial_update():
    assert validate_edit({'price': '20'}) is None


# ---------------------------------------------------------------------------
# US-27 — validate_sort
# ---------------------------------------------------------------------------

def test_validate_sort_accepts_each_known_option():
    for option in SORT_CLAUSES:
        assert validate_sort(option) is None


def test_validate_sort_treats_blank_as_default_ok():
    assert validate_sort('') is None
    assert validate_sort(None) is None


def test_validate_sort_rejects_unknown_value():
    err = validate_sort('cheapest')
    assert err is not None
    for option in SORT_CLAUSES:
        assert option in err


def test_sort_clauses_never_contain_semicolons():
    # Guard against accidental SQL injection surface in the whitelist itself.
    for clause in SORT_CLAUSES.values():
        assert ';' not in clause