"""API integration tests for POST /api/auth/logout (US-25).

Covers:
  TC-LGT-001  Active session logout returns HTTP 200
  TC-LGT-002  GET /listings/new after logout returns HTTP 401
  TC-LGT-003  Replayed session token after logout returns HTTP 401
  TC-LGT-004  Logout with no session returns HTTP 401
  Regression  Login page still works after logout implementation
"""

import unittest

from ..base import SwapLahTestCase


class TestLogout(SwapLahTestCase):
    """API integration tests for the logout endpoint."""

    def test_tc_lgt_001_active_session_logout_returns_200(self):
        """TC-LGT-001: Valid logout of an active session returns HTTP 200."""
        self.create_user()
        token = self.login_user("alice@student.nyp.edu.sg", "Password1!")

        resp = self._client.post(
            "/api/auth/logout",
            headers=self.auth_headers(token),
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertIn("message", body)
        self.assertIn("logged out", body["message"].lower())

    def test_tc_lgt_002_protected_route_blocked_after_logout(self):
        """TC-LGT-002: Accessing a protected route after logout returns HTTP 401."""
        self.create_user()
        token = self.login_user("alice@student.nyp.edu.sg", "Password1!")

        # Log out
        self._client.post(
            "/api/auth/logout",
            headers=self.auth_headers(token),
        )

        # Attempt to access a protected route with the now-invalidated token
        resp = self._client.get(
            "/api/auth/listings/new",
            headers=self.auth_headers(token),
        )
        self.assertEqual(resp.status_code, 401)

    def test_tc_lgt_003_replayed_token_after_logout_returns_401(self):
        """TC-LGT-003: Token replay after logout is rejected — server-side invalidation."""
        self.create_user()
        token = self.login_user("alice@student.nyp.edu.sg", "Password1!")

        # First logout — token is invalidated
        logout_resp = self._client.post(
            "/api/auth/logout",
            headers=self.auth_headers(token),
        )
        self.assertEqual(logout_resp.status_code, 200)

        # Replay the same token — must return 401
        replay_resp = self._client.post(
            "/api/auth/logout",
            headers=self.auth_headers(token),
        )
        self.assertEqual(replay_resp.status_code, 401)

    def test_tc_lgt_004_logout_without_session_returns_401(self):
        """TC-LGT-004: POST /api/auth/logout with no token returns HTTP 401."""
        resp = self._client.post("/api/auth/logout")
        self.assertEqual(resp.status_code, 401)
        self.assertIn("error", resp.get_json())


class TestLoginRegression(SwapLahTestCase):
    """Regression tests: login functionality must be unaffected by logout changes."""

    def test_login_returns_200_and_token(self):
        self.create_user()
        resp = self._client.post(
            "/api/auth/login",
            json={"email": "alice@student.nyp.edu.sg", "password": "Password1!"},
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertIn("token", body)
        self.assertTrue(body["token"])

    def test_wrong_password_returns_401(self):
        self.create_user()
        resp = self._client.post(
            "/api/auth/login",
            json={"email": "alice@student.nyp.edu.sg", "password": "WrongPass!"},
        )
        self.assertEqual(resp.status_code, 401)

    def test_missing_fields_returns_400(self):
        resp = self._client.post("/api/auth/login", json={})
        self.assertEqual(resp.status_code, 400)

    def test_login_page_stub_returns_200(self):
        resp = self._client.get("/login")
        self.assertEqual(resp.status_code, 200)

    def test_browser_session_login_and_logout_flow(self):
        """UI login also creates a browser session cookie for page navigation."""
        self.create_user()

        login_resp = self._client.post(
            "/api/auth/login",
            json={"email": "alice@student.nyp.edu.sg", "password": "Password1!"},
        )
        self.assertEqual(login_resp.status_code, 200)

        profile_resp = self._client.get("/profile")
        self.assertEqual(profile_resp.status_code, 200)
        self.assertIn(b'profile-container', profile_resp.data)

        logout_resp = self._client.post("/api/auth/logout")
        self.assertEqual(logout_resp.status_code, 200)

        blocked_resp = self._client.get("/profile")
        self.assertIn(blocked_resp.status_code, (301, 302))
        self.assertIn("login", blocked_resp.headers.get("Location", ""))


if __name__ == "__main__":
    unittest.main()
