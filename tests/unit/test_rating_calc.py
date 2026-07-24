"""Unit tests for calculate_average_rating, calculate_rating_breakdown and
parse_review_filters.

Coverage target: ≥ 60% of app/reviews/utils.py
Named after wiki TC IDs / AC numbers where applicable.
"""
from app.reviews.utils import (
    calculate_average_rating,
    calculate_rating_breakdown,
    parse_review_filters,
    validate_response_text,
    validate_review_report,
    REVIEW_REPORT_REASONS,
)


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
# calculate_rating_breakdown — US-30
# ---------------------------------------------------------------------------

def test_us30_ac2_breakdown_5_5_4_2():
    """AC2: ratings 5,5,4,2 → 2×5★, 1×4★, 0×3★, 1×2★, 0×1★."""
    assert calculate_rating_breakdown(_r(5, 5, 4, 2)) == {5: 2, 4: 1, 3: 0, 2: 1, 1: 0}


def test_us30_ac3_empty_breakdown_all_zero():
    """AC3: no reviews → every tier present and zero (caller hides breakdown)."""
    assert calculate_rating_breakdown([]) == {5: 0, 4: 0, 3: 0, 2: 0, 1: 0}


def test_us30_breakdown_single_review():
    """A single 3★ review fills only the 3-star tier."""
    assert calculate_rating_breakdown(_r(3)) == {5: 0, 4: 0, 3: 1, 2: 0, 1: 0}


def test_us30_breakdown_always_has_all_five_tiers():
    """Tiers with zero reviews are still present so the UI renders 5→1."""
    breakdown = calculate_rating_breakdown(_r(5))
    assert sorted(breakdown.keys()) == [1, 2, 3, 4, 5]


def test_us30_breakdown_counts_match_total():
    """Sum of all tiers equals the number of reviews (consistent with count)."""
    ratings = [5, 5, 4, 3, 3, 3, 2, 1, 1, 5]
    breakdown = calculate_rating_breakdown(_r(*ratings))
    assert sum(breakdown.values()) == len(ratings)
    assert breakdown == {5: 3, 4: 1, 3: 3, 2: 1, 1: 2}


def test_us30_breakdown_ignores_out_of_range_defensively():
    """A junk rating can't occur (DB CHECK) but must not crash the page."""
    assert calculate_rating_breakdown(_r(5, 99)) == {5: 1, 4: 0, 3: 0, 2: 0, 1: 0}


# ---------------------------------------------------------------------------
# US-49 — average calculation ACs (server-side, 1 dp)
# ---------------------------------------------------------------------------

def test_us49_ac2_average_4_3_5_is_4_0():
    """AC2: ratings 4, 3, 5 → 4.0 (sum / count)."""
    assert calculate_average_rating(_r(4, 3, 5)) == 4.0


def test_us49_ac4_rounding_one_decimal_place():
    """AC4: ratings 5, 4, 4 → 4.3, never 4.33/4.333."""
    assert calculate_average_rating(_r(5, 4, 4)) == 4.3


def test_us49_ac6_average_updates_with_new_review():
    """AC6: three reviews at 4.0 plus a new 5★ → 4.3 (17/4 = 4.25, half-up)."""
    assert calculate_average_rating(_r(4, 4, 4)) == 4.0
    assert calculate_average_rating(_r(4, 4, 4, 5)) == 4.3


# ---------------------------------------------------------------------------
# validate_review_report — US-50 (AC2 required fields / reason whitelist)
# ---------------------------------------------------------------------------

def test_us50_ac2_missing_reason_rejected():
    assert validate_review_report(None, 'This review is fake') is not None
    assert validate_review_report('', 'This review is fake') is not None


def test_us50_ac2_invalid_reason_rejected():
    """Reason must come from the dropdown whitelist."""
    assert validate_review_report('Because I said so', 'desc') is not None


def test_us50_ac2_missing_description_rejected():
    for reason in REVIEW_REPORT_REASONS[:1]:
        assert validate_review_report(reason, None) is not None
        assert validate_review_report(reason, '') is not None
        assert validate_review_report(reason, '   \n ') is not None


def test_us50_description_over_1000_chars_rejected():
    assert validate_review_report('Spam', 'x' * 1001) is not None


def test_us50_valid_report_passes():
    for reason in REVIEW_REPORT_REASONS:
        assert validate_review_report(reason, 'Contains personal attacks') is None


def test_us50_non_string_description_rejected():
    assert validate_review_report('Spam', 42) is not None


# ---------------------------------------------------------------------------
# validate_response_text — US-39 (AC4 empty, AC5 length)
# ---------------------------------------------------------------------------

def test_us39_ac4_missing_text_rejected():
    """AC4: absent body field (None) → validation error."""
    assert validate_response_text(None) is not None


def test_us39_ac4_empty_string_rejected():
    assert validate_response_text('') is not None


def test_us39_ac4_whitespace_only_rejected():
    """AC4: whitespace-only text is treated as empty."""
    assert validate_response_text('   \n\t  ') is not None


def test_us39_ac4_non_string_rejected():
    """JSON numbers/bools/lists must not crash — rejected as invalid."""
    for bad in (42, True, ['x'], {'text': 'x'}):
        assert validate_response_text(bad) is not None


def test_us39_ac5_501_chars_rejected():
    """AC5: one character over the 500 limit → validation error."""
    assert validate_response_text('x' * 501) is not None


def test_us39_ac5_exactly_500_chars_allowed():
    """AC5 boundary: exactly 500 characters is valid (limit is inclusive)."""
    assert validate_response_text('x' * 500) is None


def test_us39_valid_text_passes():
    assert validate_response_text('Thanks for the kind review!') is None


def test_us39_surrounding_whitespace_not_counted():
    """Whitespace around the text is trimmed before the length check."""
    assert validate_response_text('  ' + 'x' * 500 + '  ') is None


# ---------------------------------------------------------------------------
# parse_review_filters — US-20
# ---------------------------------------------------------------------------

def test_us20_empty_rating_param_means_no_filter():
    """?rating= (empty — the page form's 'All ratings' option) is NOT an error.

    The profile filter form always submits rating= alongside sort=; treating
    the empty string as invalid silently reset sort to default, making the
    sort dropdown a no-op on the page (caught by the US-20 Selenium test).
    """
    assert parse_review_filters({'sort': 'oldest', 'rating': ''}) == ('oldest', None, None)


def test_us20_empty_rating_keeps_default_sort():
    assert parse_review_filters({'rating': ''}) == ('newest', None, None)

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
