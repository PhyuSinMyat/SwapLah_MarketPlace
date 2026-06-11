"""Pure validation functions for offers module.

These functions are unit-testable and contain no database logic.
Each function returns (is_valid: bool, error_message: str | None).
"""


def validate_price_offer(price_offer):
    """Validate price offer amount.

    Args:
        price_offer: The proposed price (can be int, float, or string)

    Returns:
        tuple: (is_valid: bool, error_message: str | None)

    Rules:
        - Must not be None
        - Must be convertible to float
        - Must be positive (> 0)
    """
    if price_offer is None:
        return False, "Price offer is required for price-type offers"

    try:
        price = float(price_offer)
    except (ValueError, TypeError):
        return False, "Price must be a valid number"

    if price < 0:
        return False, "Price cannot be negative"

    if price == 0:
        return False, "Price must be greater than zero"

    return True, None


def validate_swap_listing_id(swap_listing_id, buyer_listings):
    """Validate swap listing belongs to buyer.

    Args:
        swap_listing_id: The listing ID to swap
        buyer_listings: List of listing IDs owned by buyer

    Returns:
        tuple: (is_valid: bool, error_message: str | None)

    Rules:
        - Must not be None
        - Must be convertible to int
        - Must be in buyer's listing IDs
    """
    if swap_listing_id is None:
        return False, "Swap listing ID is required for swap-type offers"

    try:
        listing_id = int(swap_listing_id)
    except (ValueError, TypeError):
        return False, "Swap listing ID must be a valid integer"

    if listing_id not in buyer_listings:
        return False, "You can only offer items from your own listings."

    return True, None


def validate_offer_ownership(offer_seller_id, current_user_id):
    """Check if current user owns the listing being offered on.

    Args:
        offer_seller_id: The seller ID of the listing
        current_user_id: The ID of the user making the offer

    Returns:
        tuple: (is_valid: bool, error_message: str | None)

    Rules:
        - Users cannot make offers on their own listings
    """
    if offer_seller_id == current_user_id:
        return False, "Cannot make offer on your own listing"

    return True, None


def validate_offer_type(offer_type):
    """Validate offer type is valid.

    Args:
        offer_type: The type of offer ('price' or 'swap')

    Returns:
        tuple: (is_valid: bool, error_message: str | None)
    """
    if not offer_type:
        return False, "Offer type is required"

    normalized = offer_type.lower().strip()

    if normalized not in ["price", "swap"]:
        return False, "Offer type must be 'price' or 'swap'"

    return True, None
