"""Unit tests for profile validation helpers (US-05).

Covers:
  validate_display_name()    — TC-PRF-005 (blank rejected) + positive case
  validate_contact_number()  — TC-PRF-006 (non-numeric), TC-PRF-007 (too short),
                               TC-PRF-008 (exactly 8 digits, boundary)
  enforce_immutable_fields() — TC-PRF-003 (email), TC-PRF-004 (student_id)
  check_profile_ownership()  — TC-PRF-009 (unit aspect)
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.profile.validators import (
    check_profile_ownership,
    enforce_immutable_fields,
    validate_contact_number,
    validate_display_name,
)


class TestValidateDisplayName(unittest.TestCase):
    """validate_display_name() unit tests."""

    def test_valid_name_accepted(self):
        ok, reason = validate_display_name("Alice Tan")
        self.assertTrue(ok)
        self.assertEqual(reason, "")

    def test_blank_whitespace_rejected(self):
        """TC-PRF-005 — whitespace-only string is blank."""
        ok, reason = validate_display_name("   ")
        self.assertFalse(ok)
        self.assertTrue(reason)

    def test_empty_string_rejected(self):
        ok, reason = validate_display_name("")
        self.assertFalse(ok)
        self.assertTrue(reason)

    def test_single_character_name_accepted(self):
        ok, _ = validate_display_name("A")
        self.assertTrue(ok)


class TestValidateContactNumber(unittest.TestCase):
    """validate_contact_number() unit tests."""

    def test_exactly_8_digits_accepted(self):
        """TC-PRF-008 boundary — minimum valid length."""
        ok, reason = validate_contact_number("91234567")
        self.assertTrue(ok)
        self.assertEqual(reason, "")

    def test_leading_zero_8_digits_accepted(self):
        """Singapore numbers may start with 0; leading zeros must not be stripped."""
        ok, reason = validate_contact_number("01234567")
        self.assertTrue(ok)
        self.assertEqual(reason, "")

    def test_10_digit_number_accepted(self):
        ok, _ = validate_contact_number("6591234567")
        self.assertTrue(ok)

    def test_alphanumeric_rejected(self):
        """TC-PRF-006 — letters in contact number must be rejected."""
        ok, reason = validate_contact_number("912ABC67")
        self.assertFalse(ok)
        self.assertTrue(reason)

    def test_spaces_in_number_rejected(self):
        """TC-PRF-006 (variant) — spaces are not digits."""
        ok, reason = validate_contact_number("9123 567")
        self.assertFalse(ok)
        self.assertTrue(reason)

    def test_7_digit_number_rejected(self):
        """TC-PRF-007 — one digit below minimum must be rejected."""
        ok, reason = validate_contact_number("9123456")
        self.assertFalse(ok)
        self.assertTrue(reason)

    def test_empty_string_rejected(self):
        ok, reason = validate_contact_number("")
        self.assertFalse(ok)
        self.assertTrue(reason)


class TestEnforceImmutableFields(unittest.TestCase):
    """enforce_immutable_fields() unit tests."""

    def test_mutable_only_payload_is_safe(self):
        payload = {"display_name": "Alice Updated", "contact_number": "91234567"}
        ok, reason = enforce_immutable_fields(
            payload, "alice@nyp.edu.sg", "S1000001A"
        )
        self.assertTrue(ok)
        self.assertEqual(reason, "")

    def test_same_email_in_payload_is_safe(self):
        payload = {"email": "alice@nyp.edu.sg"}
        ok, _ = enforce_immutable_fields(
            payload, "alice@nyp.edu.sg", "S1000001A"
        )
        self.assertTrue(ok)

    def test_changed_email_rejected(self):
        """TC-PRF-003 (unit) — changed email must be flagged."""
        payload = {"email": "hacker@evil.com"}
        ok, reason = enforce_immutable_fields(
            payload, "alice@nyp.edu.sg", "S1000001A"
        )
        self.assertFalse(ok)
        self.assertTrue(reason)

    def test_changed_student_id_rejected(self):
        """TC-PRF-004 (unit) — changed student_id must be flagged."""
        payload = {"student_id": "S9999999Z"}
        ok, reason = enforce_immutable_fields(
            payload, "alice@nyp.edu.sg", "S1000001A"
        )
        self.assertFalse(ok)
        self.assertTrue(reason)


class TestCheckProfileOwnership(unittest.TestCase):
    """check_profile_ownership() unit tests."""

    def test_same_user_id_passes(self):
        ok, reason = check_profile_ownership(1, 1)
        self.assertTrue(ok)
        self.assertEqual(reason, "")

    def test_different_user_id_fails(self):
        """TC-PRF-009 (unit) — different user IDs must fail."""
        ok, reason = check_profile_ownership(1, 2)
        self.assertFalse(ok)
        self.assertTrue(reason)


if __name__ == "__main__":
    unittest.main()
