"""Unit tests for validate_transaction_status in app/offers/validators.py (US-43).

Pure-function tests — no Flask app context or database needed.

Test Coverage:
- Each of the three allowed statuses passes, case-insensitively (AC2)
- None/empty/unknown values are rejected (AC8's status-model equivalent —
  no live API endpoint accepts a client-supplied status in this app, since
  transactions are only ever created/finalised by accept_offer(), so this
  validator has no runtime call site yet; it exists to document the status
  model per the Definition of Done and to guard any future status-mutation
  endpoint that might reuse it)

Total: 7 unit tests
"""

import unittest
from app.offers.validators import validate_transaction_status, VALID_TRANSACTION_STATUSES


class TestValidateTransactionStatus(unittest.TestCase):
    """Test cases for validate_transaction_status function."""

    def test_completed_is_valid(self):
        is_valid, error = validate_transaction_status('completed')
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_pending_is_valid(self):
        is_valid, error = validate_transaction_status('pending')
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_cancelled_is_valid(self):
        is_valid, error = validate_transaction_status('cancelled')
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_valid_status_is_case_insensitive(self):
        is_valid, error = validate_transaction_status('COMPLETED')
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_unknown_status_is_rejected(self):
        is_valid, error = validate_transaction_status('shipped')
        self.assertFalse(is_valid)
        self.assertIn('Invalid transaction status', error)

    def test_empty_or_none_status_is_rejected(self):
        is_valid, error = validate_transaction_status(None)
        self.assertFalse(is_valid)
        self.assertIsNotNone(error)

        is_valid, error = validate_transaction_status('')
        self.assertFalse(is_valid)
        self.assertIsNotNone(error)

    def test_valid_statuses_model_matches_ac2(self):
        """AC2 lists exactly PENDING/COMPLETED/CANCELLED as the status model."""
        self.assertEqual(VALID_TRANSACTION_STATUSES, {'pending', 'completed', 'cancelled'})


if __name__ == "__main__":
    unittest.main()
