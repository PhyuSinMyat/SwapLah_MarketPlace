"""Validation functions for offers.

Pure validation functions that return (is_valid, error_message) tuples.
Used by routes.py to validate offer submissions.
"""


def validate_price_offer(price_offer):
    """Validate price offer amount.

    Args:
        price_offer: Price value to validate (can be int, float, or string)

    Returns:
        tuple: (is_valid: bool, error_message: str or None)
    """
    if price_offer is None:
        return False, "Price offer is required for price offers"

    try:
        price = float(price_offer)
    except (ValueError, TypeError):
        return False, "Price offer must be a valid number"

    if price < 0:
        return False, "Price offer cannot be negative"

    if price == 0:
        return False, "Price offer must be greater than zero"

    return True, None


def validate_swap_listing_id(swap_listing_id, buyer_active_listings):
    """Validate swap listing ID is owned by buyer.

    Args:
        swap_listing_id: Listing ID to validate
        buyer_active_listings: List of buyer's active listing IDs

    Returns:
        tuple: (is_valid: bool, error_message: str or None)
    """
    if swap_listing_id is None:
        return False, "Swap listing ID is required for swap offers"

    try:
        swap_id = int(swap_listing_id)
    except (ValueError, TypeError):
        return False, "Swap listing ID must be a valid integer"

    if swap_id not in buyer_active_listings:
        return False, "You can only offer items from your own listings"

    return True, None


def validate_offer_ownership(listing_seller_id, buyer_id):
    """Validate buyer is not the listing owner.

    Args:
        listing_seller_id: ID of listing owner
        buyer_id: ID of buyer making offer

    Returns:
        tuple: (is_valid: bool, error_message: str or None)
    """
    if listing_seller_id == buyer_id:
        return False, "You cannot make an offer on your own listing"

    return True, None


def validate_offer_acceptance(offer, current_user_id):
    """Validate an offer can be accepted by current_user_id (US-13).

    Args:
        offer: dict-like row with seller_id, listing_status, status
            (e.g. a sqlite3.Row or plain dict)
        current_user_id: ID of the user attempting the acceptance

    Returns:
        tuple: (is_valid: bool, error_message: str or None, status_code: int or None)
    """
    if offer is None:
        return False, "Offer not found", 404

    if offer["seller_id"] != current_user_id:
        return False, "Only listing owner can accept offers", 403

    if offer["listing_status"] != 'active':
        return False, "Cannot accept offer on deleted or unavailable listing", 400

    if offer["status"] != "pending":
        return False, f"This offer has already been {offer['status']}", 409

    return True, None, None


def validate_offer_rejection(offer, current_user_id):
    """Validate an offer can be rejected by current_user_id (US-22).

    Args:
        offer: dict-like row with seller_id, listing_status,
            listing_is_deleted, status (e.g. a sqlite3.Row or plain dict)
        current_user_id: ID of the user attempting the rejection

    Returns:
        tuple: (is_valid: bool, error_message: str or None, status_code: int or None)
    """
    if offer is None:
        return False, "Offer not found", 404

    if offer["seller_id"] != current_user_id:
        return False, "Only listing owner can reject offers", 403

    if offer["listing_status"] != 'active' or offer["listing_is_deleted"]:
        return False, "Cannot reject offer on deleted or unavailable listing", 400

    if offer["status"] != "pending":
        return False, f"This offer has already been {offer['status']}", 409

    return True, None, None


def validate_offer_type(offer_type):
    """Validate offer type is 'price' or 'swap'.

    Args:
        offer_type: Offer type string to validate

    Returns:
        tuple: (is_valid: bool, error_message: str or None)
    """
    if not offer_type:
        return False, "Offer type is required"

    offer_type_clean = str(offer_type).strip().lower()

    if offer_type_clean not in ['price', 'swap']:
        return False, "Offer type must be 'price' or 'swap'"

    return True, None


def derive_transaction_fields(offer_type, price_offer, swap_listing_id):
    """Derive a transaction's type/amount/swap_listing_id from an offer (US-23 AC8).

    A price offer becomes a 'sale' transaction carrying the agreed amount;
    a swap offer becomes a 'swap' transaction carrying the swapped listing
    instead, with no monetary amount.

    Args:
        offer_type: 'price' or 'swap'
        price_offer: the offer's proposed price (used only for 'price')
        swap_listing_id: the offer's swap listing id (used only for 'swap')

    Returns:
        tuple: (transaction_type: str, amount: float or None,
                swap_listing_id: int or None)
    """
    if offer_type == "price":
        return "sale", price_offer, None
    return "swap", None, swap_listing_id


def build_my_offers_response(offers):
    """Shape a buyer's submitted-offers list into the API response (US-33).

    Pure function — takes plain dicts (already fetched from the DB) so it's
    unit-testable without a database or Flask app context.

    Args:
        offers: list of offer dicts, already sorted newest-first

    Returns:
        dict: {"total_offers": int, "offers": list, "message": str} —
            "message" (AC8's exact empty-state copy) is only present when
            the buyer has never submitted an offer.
    """
    if not offers:
        return {
            "total_offers": 0,
            "message": "You have not submitted any offers yet.",
            "offers": []
        }
    return {
        "total_offers": len(offers),
        "offers": offers
    }


def build_transaction_history_response(transactions):
    """Shape a user's transaction history into the API response (US-32).

    Pure function — same reasoning as build_my_offers_response(): a plain
    list of dicts in, a plain envelope dict out, no Flask/DB dependency.

    Args:
        transactions: list of transaction dicts, already sorted newest-first

    Returns:
        dict: {"total_transactions": int, "transactions": list, "message":
            str} — "message" (AC5's exact empty-state copy) is only
            present when the user has no completed transactions at all.
    """
    if not transactions:
        return {
            "total_transactions": 0,
            "message": "You have no completed transactions yet.",
            "transactions": []
        }
    return {
        "total_transactions": len(transactions),
        "transactions": transactions
    }


# US-43: the only statuses a transaction can ever hold. Transactions in this
# app are created already-finalised at offer-acceptance time (there is no
# separate "place an order" step), so 'completed' is the only value any
# real code path currently writes — 'pending'/'cancelled' are reserved for
# a possible future dispute/cancellation flow but validated here now so the
# status model itself doesn't drift once such a flow exists.
VALID_TRANSACTION_STATUSES = frozenset({'pending', 'completed', 'cancelled'})


def validate_transaction_status(status):
    """Validate a transaction status against the allowed model (US-43 AC8).

    Case-insensitive: 'COMPLETED', 'Completed', and 'completed' are all
    treated as the same valid value, matching how app/reviews/routes.py's
    REVIEWABLE_STATUSES check already normalises this same column.

    Args:
        status: the status value to validate

    Returns:
        tuple: (is_valid: bool, error_message: str or None)
    """
    if not status or str(status).lower() not in VALID_TRANSACTION_STATUSES:
        return False, f"Invalid transaction status: {status!r}"
    return True, None


def describe_transaction_type(transaction_type):
    """Human-readable label for a stored transaction type (US-42 AC2/AC3/AC4).

    Pure function — transactions are stored as 'sale'/'swap' (see
    derive_transaction_fields), but the detail view must display the exact
    wording "Price Offer" / "Swap Offer".

    Args:
        transaction_type: 'sale' or 'swap', as stored on the transaction row

    Returns:
        str: "Price Offer" or "Swap Offer"
    """
    return "Price Offer" if transaction_type == "sale" else "Swap Offer"
