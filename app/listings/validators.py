"""Validation utilities for the Listings epic (US-06 Create, US-07 Edit).

Pure functions — no Flask or DB imports — so they are unit-testable in
isolation and shared by both the create (POST) and edit (PUT) handlers.

Each validator returns an error string (suitable for an HTTP 400 body) or
None when the value is acceptable.
"""

# Accepted listing categories. AC3 of US-06 requires the API to state these
# back to the caller when an invalid category is submitted.
VALID_CATEGORIES = (
    'Textbooks',
    'Electronics',
    'Furniture',
    'Clothing',
    'Stationery',
    'Lab Equipment',
    'Others',
)

# Accepted item conditions (US-06/AC4, exact wording from the user story).
VALID_CONDITIONS = ('New', 'Like New', 'Good', 'Fair')

# Fields a seller must supply when creating a listing (image handled separately
# because it can arrive as an uploaded file rather than a body field).
REQUIRED_CREATE_FIELDS = ('title', 'description', 'price', 'category', 'condition')

# Fields a seller may change when editing (US-07 — image is not editable here).
EDITABLE_FIELDS = ('title', 'description', 'price', 'category', 'condition')

# Accepted sort options (US-27). Each maps to a safe ORDER BY clause built only
# from these fixed strings — the caller's raw ?sort= value is NEVER interpolated
# into SQL, so this stays injection-safe. A stable tie-breaker on id keeps the
# order deterministic when two rows share a price/timestamp.
SORT_CLAUSES = {
    'price_asc': 'price ASC, id DESC',
    'price_desc': 'price DESC, id DESC',
    'date_desc': 'created_at DESC, id DESC',
    'date_asc': 'created_at ASC, id ASC',
}

# Order used when no ?sort= is supplied — newest first (matches US-16 behaviour).
DEFAULT_SORT = 'date_desc'


def _is_blank(value):
    """True if value is None or an empty/whitespace-only string."""
    if value is None:
        return True
    return isinstance(value, str) and value.strip() == ''


def validate_category(value):
    """Return an error if category is not in the accepted list, else None."""
    if value not in VALID_CATEGORIES:
        return 'category must be one of: ' + ', '.join(VALID_CATEGORIES)
    return None


def validate_condition(value):
    """Return an error if condition is not in the accepted list, else None."""
    if value not in VALID_CONDITIONS:
        return 'condition must be one of: ' + ', '.join(VALID_CONDITIONS)
    return None


def validate_sort(value):
    """Return an error if *value* is not a supported sort option, else None (US-27).

    Blank/omitted is acceptable — the caller falls back to DEFAULT_SORT. Any
    non-empty value that is not a known key is rejected with the valid options
    listed (US-27/AC4).
    """
    if not value:
        return None
    if value not in SORT_CLAUSES:
        return 'sort must be one of: ' + ', '.join(SORT_CLAUSES)
    return None


def normalize_price(value):
    """Coerce *value* to a positive float rounded to 2 dp.

    Returns (price, None) on success or (None, error_string) on failure.
    Accepts ints, floats, and numeric strings (form fields arrive as strings).
    Rejects booleans explicitly so JSON `true` is never stored as price 1.
    """
    if isinstance(value, bool):
        return None, 'price must be a positive number'
    try:
        price = float(value)
    except (TypeError, ValueError):
        return None, 'price must be a positive number'
    if price <= 0:
        return None, 'price must be a positive number'
    return round(price, 2), None


def validate_create(data, has_image):
    """Validate a create-listing payload (US-06).

    Order matters: blank required fields (AC2) are reported before format
    errors so the caller learns what is missing first. *has_image* signals
    whether an image file or image reference accompanied the request.
    """
    if not data:
        return 'Request body is required'

    for field in REQUIRED_CREATE_FIELDS:
        if _is_blank(data.get(field)):
            return f'{field} is required'

    if not has_image:
        return 'image is required'

    return (
        validate_category(data.get('category'))
        or validate_condition(data.get('condition'))
        or normalize_price(data.get('price'))[1]
    )


def validate_edit(data):
    """Validate an edit-listing payload (US-07).

    Partial updates are allowed — only the supplied editable fields are
    validated — but at least one editable field must be present and no
    supplied field may be blank.
    """
    if not data:
        return 'Request body is required'

    provided = [f for f in EDITABLE_FIELDS if f in data]
    if not provided:
        return 'At least one field must be provided to update'

    # Check for blank fields
    for field in provided:
        if _is_blank(data.get(field)):
            return f'{field} cannot be blank'

    # Validate field-specific rules
    validations = [
        ('category', validate_category(data.get('category')) if 'category' in data else None),
        ('condition', validate_condition(data.get('condition')) if 'condition' in data else None),
        ('price', normalize_price(data.get('price'))[1] if 'price' in data else None),
    ]

    for _, error in validations:
        if error:
            return error

    return None
