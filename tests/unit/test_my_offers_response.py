"""Unit tests for build_my_offers_response in app/offers/validators.py (US-33).

Pure-function tests — no Flask app context or database needed, since
build_my_offers_response takes a plain list of dicts and returns a plain
response dict.

Test Coverage:
- Empty list -> AC8's exact empty-state message
- Non-empty list -> total_offers count + offers passed through unchanged

Total: 3 unit tests
"""

import unittest
from app.offers.validators import build_my_offers_response


class TestBuildMyOffersResponse(unittest.TestCase):
    """Test cases for build_my_offers_response function."""

    def test_empty_list_returns_ac8_message(self):
        """AC8: no submitted offers yet returns the exact required copy."""
        result = build_my_offers_response([])
        self.assertEqual(result["total_offers"], 0)
        self.assertEqual(result["message"], "You have not submitted any offers yet.")
        self.assertEqual(result["offers"], [])

    def test_non_empty_list_has_no_message_key(self):
        """A non-empty list should not carry the empty-state message."""
        offers = [{"id": 1, "status": "pending"}]
        result = build_my_offers_response(offers)
        self.assertEqual(result["total_offers"], 1)
        self.assertNotIn("message", result)
        self.assertEqual(result["offers"], offers)

    def test_offers_passed_through_unmodified(self):
        """The function only shapes the envelope, never mutates offer rows."""
        offers = [{"id": 1}, {"id": 2}, {"id": 3}]
        result = build_my_offers_response(offers)
        self.assertEqual(result["total_offers"], 3)
        self.assertIs(result["offers"], offers)


if __name__ == "__main__":
    unittest.main()
