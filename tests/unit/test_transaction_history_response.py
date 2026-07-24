"""Unit tests for build_transaction_history_response in app/offers/validators.py (US-32).

Pure-function tests — no Flask app context or database needed, since
build_transaction_history_response takes a plain list of dicts and returns
a plain response dict.

Test Coverage:
- Empty list -> AC5's exact empty-state message
- Non-empty list -> total_transactions count + transactions passed through unchanged

Total: 3 unit tests
"""

import unittest
from app.offers.validators import build_transaction_history_response


class TestBuildTransactionHistoryResponse(unittest.TestCase):
    """Test cases for build_transaction_history_response function."""

    def test_empty_list_returns_ac5_message(self):
        """AC5: no completed transactions yet returns the exact required copy."""
        result = build_transaction_history_response([])
        self.assertEqual(result["total_transactions"], 0)
        self.assertEqual(result["message"], "You have no completed transactions yet.")
        self.assertEqual(result["transactions"], [])

    def test_non_empty_list_has_no_message_key(self):
        """A non-empty list should not carry the empty-state message."""
        transactions = [{"id": 1, "status": "completed"}]
        result = build_transaction_history_response(transactions)
        self.assertEqual(result["total_transactions"], 1)
        self.assertNotIn("message", result)
        self.assertEqual(result["transactions"], transactions)

    def test_transactions_passed_through_unmodified(self):
        """The function only shapes the envelope, never mutates transaction rows."""
        transactions = [{"id": 1}, {"id": 2}, {"id": 3}]
        result = build_transaction_history_response(transactions)
        self.assertEqual(result["total_transactions"], 3)
        self.assertIs(result["transactions"], transactions)


if __name__ == "__main__":
    unittest.main()
