"""Integration tests for PUT /api/profile/<id> and GET /profile (US-05).

Covers:
  TC-PRF-001  Valid profile update persists to database
  TC-PRF-002  Updated fields reflected on GET /profile
  TC-PRF-003  Email modification returns HTTP 403
  TC-PRF-004  Student ID modification returns HTTP 403
  TC-PRF-005  Blank display_name returns HTTP 400
  TC-PRF-006  Non-numeric contact_number returns HTTP 400
  TC-PRF-007  Contact_number < 8 digits returns HTTP 400
  TC-PRF-008  Contact_number exactly 8 digits accepted (boundary)
  TC-PRF-009  Cross-user update returns HTTP 403
  TC-PRF-010  Unauthenticated PUT returns HTTP 401
  TC-PRF-011  Unauthenticated GET /profile redirects to /login
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tests.base import SwapLahTestCase


class TestValidProfileUpdate(SwapLahTestCase):
    """AC1: valid updates are persisted and visible on the profile page."""

    def test_tc_prf_001_valid_update_persists_to_database(self):
        uid = self.create_user()
        token = self.login_user("alice@student.nyp.edu.sg", "Password1!")

        resp = self._client.put(
            f"/api/profile/{uid}",
            json={"display_name": "Alice Updated", "contact_number": "87654321"},
            headers=self.auth_headers(token),
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertEqual(body["user"]["display_name"], "Alice Updated")
        self.assertEqual(body["user"]["contact_number"], "87654321")

    def test_tc_prf_002_updated_fields_reflected_on_profile_page(self):
        uid = self.create_user()
        token = self.login_user("alice@student.nyp.edu.sg", "Password1!")

        self._client.put(
            f"/api/profile/{uid}",
            json={"display_name": "Alicia", "contact_number": "90001234"},
            headers=self.auth_headers(token),
        )

        resp = self._client.get("/profile", headers=self.auth_headers(token))
        self.assertEqual(resp.status_code, 200)
        user = resp.get_json()["user"]
        self.assertEqual(user["display_name"], "Alicia")
        self.assertEqual(user["contact_number"], "90001234")


class TestImmutableFieldProtection(SwapLahTestCase):
    """AC2: Email and Student ID must not be modifiable."""

    def test_tc_prf_003_email_modification_rejected_with_403(self):
        uid = self.create_user()
        token = self.login_user("alice@student.nyp.edu.sg", "Password1!")

        resp = self._client.put(
            f"/api/profile/{uid}",
            json={"email": "hacker@evil.com"},
            headers=self.auth_headers(token),
        )
        self.assertEqual(resp.status_code, 403)
        self.assertIn("error", resp.get_json())

    def test_tc_prf_004_student_id_modification_rejected_with_403(self):
        uid = self.create_user()
        token = self.login_user("alice@student.nyp.edu.sg", "Password1!")

        resp = self._client.put(
            f"/api/profile/{uid}",
            json={"student_id": "S9999999Z"},
            headers=self.auth_headers(token),
        )
        self.assertEqual(resp.status_code, 403)
        self.assertIn("error", resp.get_json())


class TestFieldValidation(SwapLahTestCase):
    """AC3 + AC4: invalid fields return HTTP 400."""

    def test_tc_prf_005_blank_display_name_rejected_with_400(self):
        uid = self.create_user()
        token = self.login_user("alice@student.nyp.edu.sg", "Password1!")

        resp = self._client.put(
            f"/api/profile/{uid}",
            json={"display_name": "   "},
            headers=self.auth_headers(token),
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("error", resp.get_json())

    def test_tc_prf_006_non_numeric_contact_rejected_with_400(self):
        uid = self.create_user()
        token = self.login_user("alice@student.nyp.edu.sg", "Password1!")

        resp = self._client.put(
            f"/api/profile/{uid}",
            json={"contact_number": "9123ABC7"},
            headers=self.auth_headers(token),
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("error", resp.get_json())

    def test_tc_prf_007_short_contact_number_rejected_with_400(self):
        uid = self.create_user()
        token = self.login_user("alice@student.nyp.edu.sg", "Password1!")

        resp = self._client.put(
            f"/api/profile/{uid}",
            json={"contact_number": "9123456"},  # 7 digits
            headers=self.auth_headers(token),
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("error", resp.get_json())

    def test_tc_prf_008_exactly_8_digit_contact_accepted(self):
        uid = self.create_user()
        token = self.login_user("alice@student.nyp.edu.sg", "Password1!")

        resp = self._client.put(
            f"/api/profile/{uid}",
            json={"contact_number": "91234567"},  # exactly 8
            headers=self.auth_headers(token),
        )
        self.assertEqual(resp.status_code, 200)


class TestAccessControl(SwapLahTestCase):
    """AC5 + AC6: cross-user and unauthenticated access are blocked."""

    def test_tc_prf_009_cross_user_update_rejected_with_403(self):
        uid_a = self.create_user(
            student_id="S1000001A",
            email="alice@student.nyp.edu.sg",
            password="Password1!",
        )
        uid_b = self.create_user(
            student_id="S1000002B",
            email="bob@student.nyp.edu.sg",
            display_name="Bob",
            password="Password2!",
        )
        token_a = self.login_user("alice@student.nyp.edu.sg", "Password1!")

        # User A attempts to update User B's profile
        resp = self._client.put(
            f"/api/profile/{uid_b}",
            json={"display_name": "Hacked"},
            headers=self.auth_headers(token_a),
        )
        self.assertEqual(resp.status_code, 403)
        self.assertIn("error", resp.get_json())

    def test_tc_prf_010_unauthenticated_api_update_returns_401(self):
        uid = self.create_user()

        resp = self._client.put(
            f"/api/profile/{uid}",
            json={"display_name": "ShouldFail"},
        )
        self.assertEqual(resp.status_code, 401)

    def test_tc_prf_011_unauthenticated_profile_page_redirects_to_login(self):
        resp = self._client.get("/profile")
        # Flask issues a 302 redirect; follow it to confirm destination is /login
        self.assertIn(resp.status_code, (301, 302))
        location = resp.headers.get("Location", "")
        self.assertIn("login", location)


if __name__ == "__main__":
    unittest.main()
