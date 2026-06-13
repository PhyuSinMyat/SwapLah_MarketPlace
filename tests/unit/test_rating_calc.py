"""Unit tests for calculate_average_rating and parse_review_filters.

Coverage target: ≥ 60% of app/reviews/utils.py
Named after wiki TC IDs where applicable.
"""
from app.reviews.utils import calculate_average_rating, parse_review_filters


def _r(*ratings):
    """Shorthand: build review dicts from positional rating values."""
    return [{'rating': v} for v in ratings]


# ---------------------------------------------------------------------------
# calculate_average_rating — US-09/US-10
# ---------------------------------------------------------------------------

def test_us09_ac2_empty_list_returns_none():
    """AC2: no reviews → None (caller renders 'No ratings yet.')"""
    assert calculate_average_rating([]) is None


def test_us09_ac1_single_review():
    """AC1: single review average equals that rating."""
    assert calculate_average_rating(_r(5)) == 5.0


def test_us10_ac2_half_up_rounding_4_3_5():
    """US-10 AC2: ratings 4,3,5 → exactly 4.0 (not 3.9 from banker's rounding)."""
    assert calculate_average_rating(_r(4, 3, 5)) == 4.0


def test_us09_rounding_boundary_half_up():
    """Wiki boundary cases: [5,4] → 4.5 and [5,4,4] → 4.3 (half-up, 1 dp)."""
    assert calculate_average_rating(_r(5, 4)) == 4.5
    assert calculate_average_rating(_r(5, 4, 4)) == 4.3


def test_rating_calc_midpoint_rounds_up():
    """Decimal half-up: 2.25 → 2.3 (not 2.2 from banker's rounding)."""
    # 9 reviews of rating 2, 1 review of rating 5 → total 23, avg 2.3
    result = calculate_average_rating(_r(*([2] * 9 + [5])))
    assert result == 2.3


def test_rating_calc_all_same():
    assert calculate_average_rating(_r(3, 3, 3)) == 3.0


def test_rating_calc_min_and_max():
    assert calculate_average_rating(_r(1, 5)) == 3.0


def test_rating_calc_all_five():
    assert calculate_average_rating(_r(5, 5, 5, 5)) == 5.0


def test_rating_calc_all_one():
    assert calculate_average_rating(_r(1, 1)) == 1.0


def test_rating_calc_large_set():
    """Average across 100 identical ratings is still exact."""
    assert calculate_average_rating(_r(*([4] * 100))) == 4.0


# ---------------------------------------------------------------------------
# parse_review_filters — US-20
# ---------------------------------------------------------------------------

def test_us20_defaults_are_valid():
    """Empty args → sort='newest', rating=None, no error."""
    sort, rating, err = parse_review_filters({})
    assert sort == 'newest'
    assert rating is None
    assert err is None


def test_us20_valid_sort_oldest():
    sort, _, err = parse_review_filters({'sort': 'oldest'})
    assert sort == 'oldest'
    assert err is None


def test_us20_invalid_sort_returns_error():
    """Invalid ?sort= value → 400-eligible error, not 500."""
    _, _, err = parse_review_filters({'sort': 'random'})
    assert err is not None


def test_us20_valid_rating_filter():
    _, rating, err = parse_review_filters({'rating': '3'})
    assert rating == 3
    assert err is None


def test_us20_invalid_rating_zero():
    _, _, err = parse_review_filters({'rating': '0'})
    assert err is not None


def test_us20_invalid_rating_six():
    _, _, err = parse_review_filters({'rating': '6'})
    assert err is not None


def test_us20_invalid_rating_string():
    _, _, err = parse_review_filters({'rating': 'great'})
    assert err is not None


def test_us20_combined_valid_params():
    sort, rating, err = parse_review_filters({'sort': 'oldest', 'rating': '5'})
    assert sort == 'oldest'
    assert rating == 5
    assert err is None


def test_us20_no_matches_returns_no_error():
    """Filter params that yield no DB rows must still parse without error."""
    _, _, err = parse_review_filters({'sort': 'newest', 'rating': '1'})
    assert err is None
