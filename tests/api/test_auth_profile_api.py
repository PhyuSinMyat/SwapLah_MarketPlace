import pytest


# ===========================================================================
# US-01  POST /api/register
# ===========================================================================

VALID_PAYLOAD = {
    "student_id":     "S1234567A",
    "first_name":     "Alex",
    "last_name":      "Tan",
    "display_name":   "AlexNYP",
    "email":          "alex@mymail.nyp.edu.sg",
    "contact_number": "91234567",
    "password":       "SecurePass1",
}


class TestRegisterAPI:

    # AC1 — valid registration returns 201
    def test_valid_registration_returns_201(self, client):
        resp = client.post("/api/register", json=VALID_PAYLOAD)
        assert resp.status_code == 201
        data = resp.get_json()
        assert "redirect" in data
        assert data["redirect"] == "/login"

    # AC1 — response never contains password
    def test_registration_response_excludes_password(self, client):
        resp = client.post("/api/register", json=VALID_PAYLOAD)
        body = resp.get_json()
        user = body.get("user", {})
        assert "password"      not in user
        assert "password_hash" not in user

    # AC2 — duplicate email returns 409
    def test_duplicate_email_returns_409(self, client, seed_user):
        payload = {**VALID_PAYLOAD, "student_id": "S9999999Z"}
        resp = client.post("/api/register", json=payload)
        assert resp.status_code == 409
        assert "email already exists" in resp.get_json()["error"]

    # AC3 — duplicate student_id returns 409
    def test_duplicate_student_id_returns_409(self, client, seed_user):
        payload = {**VALID_PAYLOAD, "email": "other@mymail.nyp.edu.sg"}
        resp = client.post("/api/register", json=payload)
        assert resp.status_code == 409
        assert "Student ID is already registered" in resp.get_json()["error"]

    # AC4 — non-NYP email returns 400
    @pytest.mark.parametrize("bad_email", [
        "alex@gmail.com", "alex@nyp.edu.sg", "not-an-email",
    ])
    def test_non_nyp_email_returns_400(self, client, bad_email):
        resp = client.post("/api/register", json={**VALID_PAYLOAD, "email": bad_email})
        assert resp.status_code == 400
        assert "NYP email" in resp.get_json()["error"]

    # AC5 — missing required field returns 400 with field name in message
    @pytest.mark.parametrize("field", [
        "student_id", "first_name", "last_name",
        "display_name", "email", "contact_number", "password",
    ])
    def test_missing_field_returns_400(self, client, field):
        payload = {**VALID_PAYLOAD, field: ""}
        resp = client.post("/api/register", json=payload)
        assert resp.status_code == 400

    # AC6 — short password returns 400
    def test_short_password_returns_400(self, client):
        resp = client.post("/api/register", json={**VALID_PAYLOAD, "password": "abc"})
        assert resp.status_code == 400
        assert "8 characters" in resp.get_json()["error"]

    # AC7 — password stored as bcrypt hash in DB
    def test_password_stored_as_hash(self, client, app):
        client.post("/api/register", json=VALID_PAYLOAD)
        with app.app_context():
            from app.models.user import User
            user = User.query.filter_by(email=VALID_PAYLOAD["email"]).first()
            assert user is not None
            assert user.password_hash != VALID_PAYLOAD["password"]
            assert user.password_hash.startswith("$2b$")   # bcrypt prefix

    # AC8 — authenticated user navigating to GET /register is redirected
    def test_authenticated_user_redirected_from_register(self, client, auth_headers):
        resp = client.get("/register", headers=auth_headers,
                          follow_redirects=False)
        assert resp.status_code == 302


# ===========================================================================
# US-04  GET /profile  and  GET /profile/<user_id>
# ===========================================================================

class TestProfileAPI:

    # AC1 — own profile returns 200 with required fields
    def test_own_profile_returns_200(self, client, auth_headers):
        resp = client.get("/profile", headers=auth_headers)
        assert resp.status_code == 200
        profile = resp.get_json()["profile"]
        for field in [
            "student_id", "first_name", "last_name",
            "display_name", "email", "contact_number",
        ]:
            assert field in profile, f"Missing field: {field}"

    # AC1 — /profile/<my_id> also returns 200
    def test_own_profile_by_id_returns_200(self, client, auth_headers, seed_user):
        resp = client.get(f"/profile/{seed_user.id}", headers=auth_headers)
        assert resp.status_code == 200

    # AC2 — display name and contact number match DB exactly
    def test_profile_data_matches_database(self, client, auth_headers, seed_user):
        resp = client.get("/profile", headers=auth_headers)
        profile = resp.get_json()["profile"]
        assert profile["display_name"]   == seed_user.display_name
        assert profile["contact_number"] == seed_user.contact_number

    # AC3 — password / password_hash absent from JSON response
    def test_password_not_in_response(self, client, auth_headers):
        resp = client.get("/profile", headers=auth_headers)
        profile = resp.get_json()["profile"]
        assert "password"      not in profile
        assert "password_hash" not in profile

    # AC3 — deep scan: password_hash absent at any nesting level
    def test_password_hash_absent_at_any_level(self, client, auth_headers):
        resp = client.get("/profile", headers=auth_headers)
        raw = resp.get_data(as_text=True)
        assert "password_hash" not in raw
        assert "password"      not in raw

    # AC4 — unauthenticated access returns 401
    def test_unauthenticated_returns_401(self, client):
        resp = client.get("/profile")
        assert resp.status_code == 401

    # AC5 — accessing another user's profile returns 403
    def test_other_user_profile_returns_403(self, client, auth_headers, other_user):
        resp = client.get(f"/profile/{other_user.id}", headers=auth_headers)
        assert resp.status_code == 403
        assert "authorised" in resp.get_json()["error"].lower()