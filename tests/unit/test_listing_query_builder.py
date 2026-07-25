"""Unit tests for _build_list_query in app/listings/routes.py.

This one stays in routes.py rather than moving to validators.py, since it's
tightly coupled to the LISTINGS_SELECT_QUERY SQL literal defined alongside
it — but it's still pure (no DB call, just returns a (query, params) pair),
so it's unit-tested directly here, the same way app/reports/routes.py's
_serialize_report was tested in place before it was later promoted.
"""

from app.listings.routes import _build_list_query, LISTINGS_SELECT_QUERY


def test_build_list_query_returns_the_shared_select_query():
    query, _ = _build_list_query(category='', condition='', search_term='', sort='')
    assert query is LISTINGS_SELECT_QUERY


def test_build_list_query_blank_filters_become_none():
    _, params = _build_list_query(category='', condition='', search_term='', sort='')
    assert params['category'] is None
    assert params['condition'] is None
    assert params['search'] is None


def test_build_list_query_applies_category_and_condition():
    _, params = _build_list_query(
        category='Textbooks', condition='Good', search_term='', sort=''
    )
    assert params['category'] == 'Textbooks'
    assert params['condition'] == 'Good'


def test_build_list_query_wraps_search_term_for_like_clause():
    _, params = _build_list_query(
        category='', condition='', search_term='Python', sort=''
    )
    assert params['search'] == '%python%'


def test_build_list_query_defaults_sort_when_blank():
    _, params = _build_list_query(category='', condition='', search_term='', sort='')
    assert params['sort'] == 'date_desc'


def test_build_list_query_passes_through_explicit_sort():
    _, params = _build_list_query(
        category='', condition='', search_term='', sort='price_asc'
    )
    assert params['sort'] == 'price_asc'
