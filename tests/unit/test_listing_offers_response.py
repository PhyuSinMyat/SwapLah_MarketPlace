"""Unit tests for build_listing_offers_response in app/offers/validators.py.

Pure-function tests — no Flask app context or database needed.

Test Coverage:
- Empty list -> AC4's exact empty-state message
- Non-empty list -> total_offers count + offers passed through unchanged

Total: 3 unit tests
"""

import unittest
from app.offers.validators import build_listing_offers_response


class TestBuildListingOffersResponse(unittest.TestCase):
    """Test cases for build_listing_offers_response function."""

    def test_empty_list_returns_ac4_message(self):
        """AC4: no pending offers yet returns the exact required copy."""
        result = build_listing_offers_response(10, 'Calculus Textbook', 'pending', [])
        self.assertEqual(result["listing_id"], 10)
        self.assertEqual(result["listing_title"], 'Calculus Textbook')
        self.assertEqual(result["status_filter"], 'pending')
        self.assertEqual(result["total_offers"], 0)
        self.assertEqual(result["message"], "No pending offers yet.")
        self.assertEqual(result["offers"], [])

    def test_non_empty_list_has_no_message_key(self):
        """A non-empty list should not carry the empty-state message."""
        offers = [{"id": 1, "status": "pending"}]
        result = build_listing_offers_response(10, 'Calculus Textbook', 'pending', offers)
        self.assertEqual(result["total_offers"], 1)
        self.assertNotIn("message", result)
        self.assertEqual(result["offers"], offers)

    def test_offers_passed_through_unmodified(self):
        """The function only shapes the envelope, never mutates offer rows."""
        offers = [{"id": 1}, {"id": 2}, {"id": 3}]
        result = build_listing_offers_response(10, 'Calculus Textbook', 'accepted', offers)
        self.assertEqual(result["total_offers"], 3)
        self.assertEqual(result["status_filter"], 'accepted')
        self.assertIs(result["offers"], offers)


if __name__ == "__main__":
    unittest.main()
