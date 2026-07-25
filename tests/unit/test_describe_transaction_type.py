"""Unit tests for describe_transaction_type in app/offers/validators.py (US-42).

Pure-function tests — no Flask app context or database needed.

Test Coverage:
- 'sale' maps to AC2/AC3's required "Price Offer" wording
- 'swap' maps to AC2/AC4's required "Swap Offer" wording
- Any other value defaults to "Swap Offer" (only 'sale'/'swap' are ever
  stored — see derive_transaction_fields — so this is a safe default
  rather than a real third case)

Total: 3 unit tests
"""

import unittest
from app.offers.validators import describe_transaction_type


class TestDescribeTransactionType(unittest.TestCase):
    """Test cases for describe_transaction_type function."""

    def test_sale_maps_to_price_offer(self):
        self.assertEqual(describe_transaction_type('sale'), 'Price Offer')

    def test_swap_maps_to_swap_offer(self):
        self.assertEqual(describe_transaction_type('swap'), 'Swap Offer')

    def test_unknown_value_defaults_to_swap_offer(self):
        self.assertEqual(describe_transaction_type('unknown'), 'Swap Offer')


if __name__ == "__main__":
    unittest.main()
