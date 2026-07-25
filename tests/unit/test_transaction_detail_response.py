"""Unit tests for build_transaction_detail_response in app/offers/validators.py.

Pure-function tests — no Flask app context or database needed.

Test Coverage:
- Buyer viewing their own transaction gets role="buyer"
- Seller viewing their own transaction gets role="seller"
- transaction_type_label is derived correctly for both 'sale' and 'swap'
- The original dict is not mutated (a new shaped dict is returned)

Total: 5 unit tests
"""

import unittest
from app.offers.validators import build_transaction_detail_response


class TestBuildTransactionDetailResponse(unittest.TestCase):
    """Test cases for build_transaction_detail_response function."""

    def test_buyer_viewing_own_transaction_tagged_buyer(self):
        txn = {"buyer_id": 1, "seller_id": 2, "transaction_type": "sale"}
        result = build_transaction_detail_response(txn, current_user_id=1)
        self.assertEqual(result["role"], "buyer")

    def test_seller_viewing_own_transaction_tagged_seller(self):
        txn = {"buyer_id": 1, "seller_id": 2, "transaction_type": "sale"}
        result = build_transaction_detail_response(txn, current_user_id=2)
        self.assertEqual(result["role"], "seller")

    def test_sale_type_label_is_price_offer(self):
        txn = {"buyer_id": 1, "seller_id": 2, "transaction_type": "sale"}
        result = build_transaction_detail_response(txn, current_user_id=1)
        self.assertEqual(result["transaction_type_label"], "Price Offer")

    def test_swap_type_label_is_swap_offer(self):
        txn = {"buyer_id": 1, "seller_id": 2, "transaction_type": "swap"}
        result = build_transaction_detail_response(txn, current_user_id=1)
        self.assertEqual(result["transaction_type_label"], "Swap Offer")

    def test_original_dict_not_mutated(self):
        txn = {"buyer_id": 1, "seller_id": 2, "transaction_type": "sale"}
        build_transaction_detail_response(txn, current_user_id=1)
        self.assertNotIn("role", txn)
        self.assertNotIn("transaction_type_label", txn)


if __name__ == "__main__":
    unittest.main()
