"""Unit tests for the price_type resolution logic (requirement i)."""
from app.listings.validators import resolve_price, validate_price_type


def test_resolve_defaults_to_fixed_numeric():
    price, price_type, err = resolve_price({'price': '15.00'})
    assert (price, price_type, err) == (15.00, 'fixed', None)


def test_resolve_free_is_zero_and_ignores_price():
    price, price_type, err = resolve_price({'price_type': 'free', 'price': '99'})
    assert (price, price_type, err) == (0.0, 'free', None)


def test_resolve_swap_is_zero():
    price, price_type, err = resolve_price({'price_type': 'swap'})
    assert (price, price_type, err) == (0.0, 'swap', None)


def test_resolve_fixed_without_price_errors():
    price, price_type, err = resolve_price({'price_type': 'fixed'})
    assert price is None and price_type is None
    assert err == 'price must be a positive number'


def test_resolve_rejects_unknown_type():
    _, _, err = resolve_price({'price_type': 'barter'})
    assert 'price_type' in err


def test_validate_price_type_accepts_known():
    assert validate_price_type('free') is None
    assert validate_price_type('swap') is None
    assert validate_price_type('fixed') is None


def test_case_and_whitespace_are_normalized():
    _, price_type, err = resolve_price({'price_type': '  FREE '})
    assert price_type == 'free' and err is None
