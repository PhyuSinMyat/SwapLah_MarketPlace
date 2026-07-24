"""Unit tests for validate_offer_rejection in app/offers/validators.py (US-22).

Pure-function tests — no Flask app context or database needed, since
validate_offer_rejection takes a plain dict-like "offer" row and returns a
(is_valid, error, status_code) tuple rather than a Flask response.

Test Coverage:
- Offer not found (AC-adjacent 404)
- Non-owner rejection attempt (AC6)
- Deleted / inactive listing (AC8)
- Already accepted / already rejected offer (AC7)
- Valid pending offer owned by the current user (AC1)

Total: 8 unit tests
"""

import unittest
from app.offers.validators import validate_offer_rejection


def _offer(seller_id=2, listing_status='active', listing_is_deleted=0, status='pending'):
    """Build a plain-dict stand-in for the sqlite3.Row passed in production."""
    return {
        "seller_id": seller_id,
        "listing_status": listing_status,
        "listing_is_deleted": listing_is_deleted,
        "status": status,
    }


class TestOfferRejectionValidation(unittest.TestCase):
    """Test cases for validate_offer_rejection function."""

    def test_valid_pending_offer_owned_by_seller(self):
        """Pending offer, current user is the listing owner, listing active."""
        is_valid, error, status_code = validate_offer_rejection(_offer(), current_user_id=2)
        self.assertTrue(is_valid)
        self.assertIsNone(error)
        self.assertIsNone(status_code)

    def test_offer_not_found(self):
        """None offer should fail with 404."""
        is_valid, error, status_code = validate_offer_rejection(None, current_user_id=2)
        self.assertFalse(is_valid)
        self.assertIn("not found", error.lower())
        self.assertEqual(status_code, 404)

    def test_non_owner_cannot_reject(self):
        """User who is not the listing's seller should fail with 403."""
        is_valid, error, status_code = validate_offer_rejection(_offer(seller_id=2), current_user_id=1)
        self.assertFalse(is_valid)
        self.assertIn("owner", error.lower())
        self.assertEqual(status_code, 403)

    def test_inactive_listing_cannot_reject(self):
        """Listing with status != 'active' should fail with 400."""
        is_valid, error, status_code = validate_offer_rejection(
            _offer(listing_status='inactive'), current_user_id=2
        )
        self.assertFalse(is_valid)
        self.assertIn("unavailable", error.lower())
        self.assertEqual(status_code, 400)

    def test_soft_deleted_listing_cannot_reject(self):
        """Listing with is_deleted=1 should fail with 400 even if status is active."""
        is_valid, error, status_code = validate_offer_rejection(
            _offer(listing_is_deleted=1), current_user_id=2
        )
        self.assertFalse(is_valid)
        self.assertIn("deleted", error.lower())
        self.assertEqual(status_code, 400)

    def test_already_accepted_offer_cannot_reject(self):
        """Offer already accepted should fail with 409."""
        is_valid, error, status_code = validate_offer_rejection(
            _offer(status='accepted'), current_user_id=2
        )
        self.assertFalse(is_valid)
        self.assertIn("accepted", error.lower())
        self.assertEqual(status_code, 409)

    def test_already_rejected_offer_cannot_reject_again(self):
        """Offer already rejected should fail with 409."""
        is_valid, error, status_code = validate_offer_rejection(
            _offer(status='rejected'), current_user_id=2
        )
        self.assertFalse(is_valid)
        self.assertIn("rejected", error.lower())
        self.assertEqual(status_code, 409)

    def test_ownership_checked_before_listing_and_status(self):
        """Non-owner gets 403 even when the listing is also unavailable."""
        is_valid, error, status_code = validate_offer_rejection(
            _offer(seller_id=2, listing_status='inactive', status='accepted'),
            current_user_id=1,
        )
        self.assertFalse(is_valid)
        self.assertIn("owner", error.lower())
        self.assertEqual(status_code, 403)


if __name__ == "__main__":
    unittest.main()
