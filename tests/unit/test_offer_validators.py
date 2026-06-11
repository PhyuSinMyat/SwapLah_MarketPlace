"""Unit tests for app/offers/validators.py

Test Coverage:
- validate_price_offer: 7 test cases
- validate_swap_listing_id: 6 test cases
- validate_offer_ownership: 2 test cases
- validate_offer_type: 6 test cases

Total: 21 unit tests for comprehensive edge case coverage
"""

import unittest
from app.offers.validators import (
    validate_price_offer,
    validate_swap_listing_id,
    validate_offer_ownership,
    validate_offer_type
)


class TestPriceOfferValidation(unittest.TestCase):
    """Test cases for validate_price_offer function."""

    def test_valid_price_offer_float(self):
        """Valid float price offer should pass"""
        is_valid, error = validate_price_offer(50.00)
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_valid_price_offer_int(self):
        """Valid integer price offer should pass"""
        is_valid, error = validate_price_offer(25)
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_valid_price_offer_string_number(self):
        """String number should be converted and validated"""
        is_valid, error = validate_price_offer("25.50")
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_price_offer_none(self):
        """None price should fail with appropriate message"""
        is_valid, error = validate_price_offer(None)
        self.assertFalse(is_valid)
        self.assertIn("required", error.lower())

    def test_price_offer_negative(self):
        """Negative price should fail"""
        is_valid, error = validate_price_offer(-10.00)
        self.assertFalse(is_valid)
        self.assertIn("negative", error.lower())

    def test_price_offer_zero(self):
        """Zero price should fail"""
        is_valid, error = validate_price_offer(0)
        self.assertFalse(is_valid)
        self.assertIn("greater than zero", error.lower())

    def test_price_offer_invalid_string(self):
        """Invalid string should fail"""
        is_valid, error = validate_price_offer("abc")
        self.assertFalse(is_valid)
        self.assertIn("valid number", error.lower())


class TestSwapListingValidation(unittest.TestCase):
    """Test cases for validate_swap_listing_id function."""

    def test_valid_swap_listing_in_list(self):
        """Valid swap listing in buyer's list should pass"""
        buyer_listings = [1, 2, 3]
        is_valid, error = validate_swap_listing_id(2, buyer_listings)
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_valid_swap_listing_string_int(self):
        """String integer should be converted and validated"""
        buyer_listings = [1, 2, 3]
        is_valid, error = validate_swap_listing_id("3", buyer_listings)
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_swap_listing_not_owned(self):
        """Swap listing not owned by buyer should fail"""
        buyer_listings = [1, 2, 3]
        is_valid, error = validate_swap_listing_id(99, buyer_listings)
        self.assertFalse(is_valid)
        self.assertIn("owned by the buyer", error.lower())

    def test_swap_listing_none(self):
        """None swap listing should fail"""
        is_valid, error = validate_swap_listing_id(None, [1, 2])
        self.assertFalse(is_valid)
        self.assertIn("required", error.lower())

    def test_swap_listing_invalid_type(self):
        """Invalid type for swap listing should fail"""
        is_valid, error = validate_swap_listing_id("abc", [1, 2])
        self.assertFalse(is_valid)
        self.assertIn("valid integer", error.lower())

    def test_swap_listing_empty_buyer_list(self):
        """Swap listing with empty buyer list should fail"""
        is_valid, error = validate_swap_listing_id(1, [])
        self.assertFalse(is_valid)
        self.assertIn("owned by the buyer", error.lower())


class TestOfferOwnershipValidation(unittest.TestCase):
    """Test cases for validate_offer_ownership function."""

    def test_offer_ownership_different_users(self):
        """Offer on another user's listing should pass"""
        is_valid, error = validate_offer_ownership(1, 2)
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_offer_ownership_same_user(self):
        """Offer on own listing should fail"""
        is_valid, error = validate_offer_ownership(1, 1)
        self.assertFalse(is_valid)
        self.assertIn("own listing", error.lower())


class TestOfferTypeValidation(unittest.TestCase):
    """Test cases for validate_offer_type function."""

    def test_offer_type_price(self):
        """'price' offer type should pass"""
        is_valid, error = validate_offer_type("price")
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_offer_type_swap(self):
        """'swap' offer type should pass"""
        is_valid, error = validate_offer_type("swap")
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_offer_type_case_insensitive(self):
        """Offer type should be case insensitive"""
        is_valid, error = validate_offer_type("PRICE")
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_offer_type_with_spaces(self):
        """Offer type with spaces should be trimmed"""
        is_valid, error = validate_offer_type("  swap  ")
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_offer_type_invalid(self):
        """Invalid offer type should fail"""
        is_valid, error = validate_offer_type("trade")
        self.assertFalse(is_valid)
        self.assertIn("must be 'price' or 'swap'", error.lower())

    def test_offer_type_empty(self):
        """Empty offer type should fail"""
        is_valid, error = validate_offer_type("")
        self.assertFalse(is_valid)
        self.assertIn("required", error.lower())

    def test_offer_type_none(self):
        """None offer type should fail"""
        is_valid, error = validate_offer_type(None)
        self.assertFalse(is_valid)
        self.assertIn("required", error.lower())


if __name__ == "__main__":
    unittest.main()
