"""Unit tests for the pure response/pagination helpers in
app/listings/validators.py — extracted from app/listings/routes.py.

Pure-function tests — no Flask app context or database needed.
"""

from app.listings.validators import (
    clean_value,
    build_listing_payload,
    build_detail_payload,
    resolve_positive_int,
    resolve_pagination,
    build_listing_update_params,
    DEFAULT_PAGE_SIZE,
)


LISTING_ROW = {
    'id': 1, 'seller_id': 2, 'title': 'Desk Lamp', 'description': 'LED lamp',
    'price': 20.0, 'price_type': 'fixed', 'category': 'Furniture',
    'condition': 'Good', 'image': 'lamp.jpg',
    'created_at': '2026-07-01 00:00:00', 'updated_at': '2026-07-01 00:00:00',
}

DETAIL_ROW = dict(
    LISTING_ROW,
    display_name='Seller One', email='seller@mymail.nyp.edu.sg', contact_number='91234567',
)


# ---------------------------------------------------------------------------
# clean_value
# ---------------------------------------------------------------------------

def test_clean_value_trims_whitespace():
    assert clean_value('  hello  ') == 'hello'


def test_clean_value_passes_through_non_strings():
    assert clean_value(42) == 42
    assert clean_value(None) is None


# ---------------------------------------------------------------------------
# build_listing_payload / build_detail_payload
# ---------------------------------------------------------------------------

def test_build_listing_payload_shape():
    payload = build_listing_payload(LISTING_ROW)
    assert payload['title'] == 'Desk Lamp'
    assert payload['price'] == 20.0
    assert 'seller' not in payload


def test_build_detail_payload_adds_seller_info():
    payload = build_detail_payload(DETAIL_ROW)
    assert payload['title'] == 'Desk Lamp'
    assert payload['seller'] == {
        'display_name': 'Seller One',
        'email': 'seller@mymail.nyp.edu.sg',
        'contact_number': '91234567',
    }


# ---------------------------------------------------------------------------
# resolve_positive_int
# ---------------------------------------------------------------------------

def test_resolve_positive_int_parses_valid_value():
    assert resolve_positive_int('3', default=1) == 3


def test_resolve_positive_int_falls_back_on_non_numeric():
    assert resolve_positive_int('abc', default=1) == 1


def test_resolve_positive_int_falls_back_on_zero_or_negative():
    assert resolve_positive_int('0', default=1) == 1
    assert resolve_positive_int('-5', default=1) == 1


# ---------------------------------------------------------------------------
# resolve_pagination — US-47
# ---------------------------------------------------------------------------

def test_resolve_pagination_returns_none_when_neither_arg_given():
    assert resolve_pagination(None, None) == (None, None)


def test_resolve_pagination_defaults_page_and_limit():
    assert resolve_pagination('2', None) == (2, DEFAULT_PAGE_SIZE)
    assert resolve_pagination(None, '5') == (1, 5)


def test_resolve_pagination_parses_both_args():
    assert resolve_pagination('3', '20') == (3, 20)


# ---------------------------------------------------------------------------
# build_listing_update_params — US-07 AC2
# ---------------------------------------------------------------------------

def test_update_params_only_supplied_fields_are_set():
    params = build_listing_update_params(listing_id=1, data={'title': 'New Title'})
    assert params['title'] == 'New Title'
    assert params['description'] is None
    assert params['price_changed'] == 0
    assert params['listing_id'] == 1


def test_update_params_resolves_price_when_price_supplied():
    params = build_listing_update_params(listing_id=1, data={'price': '25.00'})
    assert params['price_changed'] == 1
    assert params['price'] == 25.0
    assert params['price_type'] == 'fixed'


def test_update_params_resolves_price_when_only_price_type_supplied():
    params = build_listing_update_params(listing_id=1, data={'price_type': 'free'})
    assert params['price_changed'] == 1
    assert params['price'] == 0.0
    assert params['price_type'] == 'free'


def test_update_params_trims_string_fields():
    params = build_listing_update_params(listing_id=1, data={'title': '  Padded  '})
    assert params['title'] == 'Padded'
