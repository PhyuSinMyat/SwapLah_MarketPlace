"""Unit tests for tag_transaction_role in app/offers/validators.py.

Pure-function tests — no Flask app context or database needed. Extracted
from a one-line decision that was previously duplicated inline in both
get_transaction_detail() and get_transaction_history() in routes.py.

Total: 2 unit tests
"""

import unittest
from app.offers.validators import tag_transaction_role


class TestTagTransactionRole(unittest.TestCase):
    """Test cases for tag_transaction_role function."""

    def test_matching_buyer_id_tags_buyer(self):
        self.assertEqual(tag_transaction_role(buyer_id=1, current_user_id=1), "buyer")

    def test_non_matching_buyer_id_tags_seller(self):
        self.assertEqual(tag_transaction_role(buyer_id=1, current_user_id=2), "seller")


if __name__ == "__main__":
    unittest.main()
