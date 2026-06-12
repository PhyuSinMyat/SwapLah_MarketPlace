"""Rating calculation and query-param validation utilities.

Used by US-09, US-10, US-20.
"""
from decimal import Decimal, ROUND_HALF_UP

VALID_SORT_VALUES = frozenset({'newest', 'oldest'})
VALID_RATING_VALUES = frozenset({1, 2, 3, 4, 5})
_ORDER_MAP = {'newest': 'DESC', 'oldest': 'ASC'}


def calculate_average_rating(reviews):
    """Return float average rounded to 1 dp (half-up rounding), or None.

    Returns None for an empty list so callers can render 'N/A' / 'No ratings yet.'
    Uses Decimal to avoid banker's rounding from bare round() — that would break
    boundary tests like ratings [4, 3, 5] → expected 4.0.
    Includes ALL reviews regardless of reviewer role (AC5).
    """
    if not reviews:
        return None
    total = sum(r['rating'] for r in reviews)
    avg = Decimal(total) / Decimal(len(reviews))
    return float(avg.quantize(Decimal('0.1'), rounding=ROUND_HALF_UP))


def sort_to_sql_direction(sort):
    """Convert validated sort param to SQL ORDER BY direction string."""
    return _ORDER_MAP.get(sort, 'DESC')


def parse_review_filters(args):
    """Parse and validate ?sort= and ?rating= query params (US-20).

    Returns (sort, rating_int_or_None, error_str_or_None).
    error_str is None when all params are valid.
    Invalid values must return 400 (never 500) — validated here before DB touch.
    """
    sort = args.get('sort', 'newest')
    rating_raw = args.get('rating')

    if sort not in VALID_SORT_VALUES:
        return None, None, f"sort must be one of {sorted(VALID_SORT_VALUES)}"

    if rating_raw is not None:
        if not rating_raw.isdigit() or int(rating_raw) not in VALID_RATING_VALUES:
            return None, None, "rating must be an integer between 1 and 5"
        return sort, int(rating_raw), None

    return sort, None, None
