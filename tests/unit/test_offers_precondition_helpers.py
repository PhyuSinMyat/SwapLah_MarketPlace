"""Unit tests for the pure precondition/response-builder helpers in
app/offers/validators.py — extracted from app/offers/routes.py.

Pure-function tests — no Flask app context or database needed.
"""

from app.offers.validators import (
    evaluate_listing_availability,
    evaluate_listing_owner_access,
    evaluate_has_active_listings,
    evaluate_swap_listing_active,
    build_price_offer_response,
    build_swap_offer_response,
    resolve_page_auth_guard,
)


# ---------------------------------------------------------------------------
# evaluate_listing_availability — US-02/US-03/US-12
# ---------------------------------------------------------------------------

def test_listing_availability_none_is_not_found():
    assert evaluate_listing_availability(None) == 'not_found'


def test_listing_availability_inactive_is_not_found():
    assert evaluate_listing_availability({"status": "deleted"}) == 'not_found'


def test_listing_availability_active_is_available():
    assert evaluate_listing_availability({"status": "active"}) is None


# ---------------------------------------------------------------------------
# evaluate_listing_owner_access — US-12 AC3/AC7
# ---------------------------------------------------------------------------

def test_owner_access_not_found_when_missing():
    assert evaluate_listing_owner_access(None, owner_id=1) == 'not_found'


def test_owner_access_not_found_when_inactive():
    listing = {"status": "deleted", "seller_id": 1}
    assert evaluate_listing_owner_access(listing, owner_id=1) == 'not_found'


def test_owner_access_forbidden_for_non_owner():
    listing = {"status": "active", "seller_id": 1}
    assert evaluate_listing_owner_access(listing, owner_id=2) == 'forbidden'


def test_owner_access_allowed_for_owner():
    listing = {"status": "active", "seller_id": 1}
    assert evaluate_listing_owner_access(listing, owner_id=1) is None


# ---------------------------------------------------------------------------
# evaluate_has_active_listings — US-03
# ---------------------------------------------------------------------------

def test_has_active_listings_true_when_present():
    assert evaluate_has_active_listings([1, 2]) is True


def test_has_active_listings_false_when_empty():
    assert evaluate_has_active_listings([]) is False


# ---------------------------------------------------------------------------
# evaluate_swap_listing_active — US-03
# ---------------------------------------------------------------------------

def test_swap_listing_active_true_when_active():
    assert evaluate_swap_listing_active({"status": "active"}) is True


def test_swap_listing_active_false_when_inactive():
    assert evaluate_swap_listing_active({"status": "deleted"}) is False


def test_swap_listing_active_false_when_none():
    assert evaluate_swap_listing_active(None) is False


# ---------------------------------------------------------------------------
# build_price_offer_response — US-02
# ---------------------------------------------------------------------------

def test_build_price_offer_response_shape():
    result = build_price_offer_response(offer_id=7, price_offer="25.50")
    assert result == {
        "message": "Price offer submitted successfully",
        "offer_id": 7,
        "offer_type": "price",
        "proposed_price": 25.5,
    }


# ---------------------------------------------------------------------------
# build_swap_offer_response — US-03
# ---------------------------------------------------------------------------

def test_build_swap_offer_response_shape():
    result = build_swap_offer_response(offer_id=8, swap_listing_id="3")
    assert result == {
        "message": "Swap offer submitted successfully",
        "offer_id": 8,
        "offer_type": "swap",
        "swap_listing_id": 3,
    }


# ---------------------------------------------------------------------------
# resolve_page_auth_guard
# ---------------------------------------------------------------------------

def test_page_guard_redirects_when_not_logged_in():
    assert resolve_page_auth_guard(is_logged_in=False) is True


def test_page_guard_allows_when_logged_in():
    assert resolve_page_auth_guard(is_logged_in=True) is False
