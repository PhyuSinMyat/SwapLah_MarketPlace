import pytest
from unittest.mock import MagicMock, patch
from app.services.profile_service import get_profile


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_user(user_id=1):
    u = MagicMock()
    u.id             = user_id
    u.student_id     = "S1234567A"
    u.first_name     = "Alex"
    u.last_name      = "Tan"
    u.display_name   = "AlexNYP"
    u.email          = "alex@mymail.nyp.edu.sg"
    u.contact_number = "91234567"
    u.to_public_dict.return_value = {
        "id":             user_id,
        "student_id":     "S1234567A",
        "first_name":     "Alex",
        "last_name":      "Tan",
        "display_name":   "AlexNYP",
        "email":          "alex@mymail.nyp.edu.sg",
        "contact_number": "91234567",
    }
    return u


# ---------------------------------------------------------------------------
# AC1 — own profile returns 200 with all required fields
# ---------------------------------------------------------------------------

@patch("app.services.profile_service.User")
def test_own_profile_returns_all_required_fields(mock_user_cls):
    mock_user_cls.query.get.return_value = _make_user(user_id=1)

    result = get_profile(requesting_user_id=1, target_user_id=1)

    required = [
        "student_id", "first_name", "last_name",
        "display_name", "email", "contact_number",
    ]
    for field in required:
        assert field in result, f"Missing field: {field}"


# ---------------------------------------------------------------------------
# AC3 — password / password_hash never appears in the response
# ---------------------------------------------------------------------------

@patch("app.services.profile_service.User")
def test_password_not_in_profile_response(mock_user_cls):
    mock_user_cls.query.get.return_value = _make_user(user_id=1)

    result = get_profile(requesting_user_id=1, target_user_id=1)

    assert "password"      not in result
    assert "password_hash" not in result


# ---------------------------------------------------------------------------
# AC2 — data is fetched from DB (User.query.get called with correct id)
# ---------------------------------------------------------------------------

@patch("app.services.profile_service.User")
def test_data_fetched_from_database(mock_user_cls):
    user = _make_user(user_id=1)
    mock_user_cls.query.get.return_value = user

    get_profile(requesting_user_id=1, target_user_id=1)

    mock_user_cls.query.get.assert_called_once_with(1)


# ---------------------------------------------------------------------------
# AC4 — unauthenticated access (handled at route layer; service test: user_id=None)
# ---------------------------------------------------------------------------

@patch("app.services.profile_service.User")
def test_user_not_found_raises_lookup(mock_user_cls):
    mock_user_cls.query.get.return_value = None

    with pytest.raises(LookupError, match="not found"):
        get_profile(requesting_user_id=1, target_user_id=1)


# ---------------------------------------------------------------------------
# AC5 — viewing another user's profile raises PermissionError
# ---------------------------------------------------------------------------

def test_viewing_other_user_profile_raises_permission_error():
    with pytest.raises(PermissionError, match="authorised"):
        get_profile(requesting_user_id=1, target_user_id=2)


# ---------------------------------------------------------------------------
# AC2 — display name and contact number match DB values exactly
# ---------------------------------------------------------------------------

@patch("app.services.profile_service.User")
def test_display_name_and_contact_match_db(mock_user_cls):
    user = _make_user(user_id=1)
    mock_user_cls.query.get.return_value = user

    result = get_profile(requesting_user_id=1, target_user_id=1)

    assert result["display_name"]   == "AlexNYP"
    assert result["contact_number"] == "91234567"