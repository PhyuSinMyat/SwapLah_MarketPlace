"""Unit tests for derive_transaction_fields in app/offers/validators.py (US-23).

Pure-function tests — no Flask app context or database needed, since
derive_transaction_fields takes plain offer field values and returns a
(transaction_type, amount, swap_listing_id) tuple.

Test Coverage:
- Price offer derives a 'sale' transaction carrying the agreed amount
- Swap offer derives a 'swap' transaction carrying the swap listing
- Cross-contamination guards (a price offer's stray swap_listing_id, or a
  swap offer's stray price_offer, must not leak into the wrong field)

Total: 4 unit tests
"""

import unittest
from app.offers.validators import derive_transaction_fields


class TestDeriveTransactionFields(unittest.TestCase):
    """Test cases for derive_transaction_fields function."""

    def test_price_offer_derives_sale_transaction(self):
        """A price offer becomes a 'sale' transaction with the agreed amount."""
        transaction_type, amount, swap_listing_id = derive_transaction_fields(
            "price", 75.0, None
        )
        self.assertEqual(transaction_type, "sale")
        self.assertEqual(amount, 75.0)
        self.assertIsNone(swap_listing_id)

    def test_swap_offer_derives_swap_transaction(self):
        """A swap offer becomes a 'swap' transaction with the swap listing."""
        transaction_type, amount, swap_listing_id = derive_transaction_fields(
            "swap", None, 5
        )
        self.assertEqual(transaction_type, "swap")
        self.assertIsNone(amount)
        self.assertEqual(swap_listing_id, 5)

    def test_price_offer_ignores_stray_swap_listing_id(self):
        """A price offer's transaction never carries a swap_listing_id."""
        transaction_type, _amount, swap_listing_id = derive_transaction_fields(
            "price", 40.0, 99
        )
        self.assertEqual(transaction_type, "sale")
        self.assertIsNone(swap_listing_id)

    def test_swap_offer_ignores_stray_price_offer(self):
        """A swap offer's transaction never carries a monetary amount."""
        transaction_type, amount, _swap_listing_id = derive_transaction_fields(
            "swap", 40.0, 5
        )
        self.assertEqual(transaction_type, "swap")
        self.assertIsNone(amount)


if __name__ == "__main__":
    unittest.main()
