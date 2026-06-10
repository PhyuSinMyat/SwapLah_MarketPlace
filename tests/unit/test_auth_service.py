import pytest
from unittest.mock import MagicMock, patch, call
from sqlalchemy.exc import IntegrityError
from app.services.auth_service import register_user


# ---------------------------------------------------------------------------
# Valid base payload
# ---------------------------------------------------------------------------

VALID_DATA = {
    "student_id":     "S1234567A",
    "first_name":     "Alex",
    "last_name":      "Tan",
    "display_name":   "AlexNYP",
    "email":          "alex@mymail.nyp.edu.sg",
    "contact_number": "91234567",
    "password":       "SecurePass1",
}


# ---------------------------------------------------------------------------
# AC1 — valid registration succeeds and returns public dict (no password)
# ---------------------------------------------------------------------------

@patch("app.services.auth_service.db")
def test_valid_registration_returns_public_dict(mock_db):
    with patch("app.services.auth_service.User") as MockUser:
        instance = MagicMock()
        instance.to_public_dict.return_value = {
            "id": 1, "email": "alex@mymail.nyp.edu.sg"
        }
        MockUser.return_value = instance

        result = register_user(VALID_DATA)

        instance.set_password.assert_called_once_with("SecurePass1")
        assert "password" not in result
        assert "password_hash" not in result


# ---------------------------------------------------------------------------
# AC2 — duplicate email → RuntimeError with correct message
# ---------------------------------------------------------------------------

@patch("app.services.auth_service.db")
def test_duplicate_email_raises_runtime_error(mock_db):
    with patch("app.services.auth_service.User"):
        orig = MagicMock()
        orig.__str__ = lambda s: "UNIQUE constraint failed: users.email"
        mock_db.session.commit.side_effect = IntegrityError("", {}, orig)

        with pytest.raises(RuntimeError, match="email already exists"):
            register_user(VALID_DATA)

        mock_db.session.rollback.assert_called_once()


# ---------------------------------------------------------------------------
# AC3 — duplicate student_id → RuntimeError with correct message
# ---------------------------------------------------------------------------

@patch("app.services.auth_service.db")
def test_duplicate_student_id_raises_runtime_error(mock_db):
    with patch("app.services.auth_service.User"):
        orig = MagicMock()
        orig.__str__ = lambda s: "UNIQUE constraint failed: users.student_id"
        mock_db.session.commit.side_effect = IntegrityError("", {}, orig)

        with pytest.raises(RuntimeError, match="Student ID is already registered"):
            register_user(VALID_DATA)


# ---------------------------------------------------------------------------
# AC4 — non-NYP email rejected
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bad_email", [
    "alex@gmail.com",
    "alex@nyp.edu.sg",
    "alex@mymail.nyp.sg",
    "not-an-email",
    "",
])
def test_non_nyp_email_rejected(bad_email):
    data = {**VALID_DATA, "email": bad_email}
    with pytest.raises(ValueError, match="NYP email"):
        register_user(data)


# ---------------------------------------------------------------------------
# AC5 — blank required fields each raise field-specific ValueError
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("field", [
    "student_id", "first_name", "last_name",
    "display_name", "email", "contact_number", "password",
])
def test_blank_field_raises_value_error(field):
    data = {**VALID_DATA, field: ""}
    with pytest.raises(ValueError):
        register_user(data)


# ---------------------------------------------------------------------------
# AC6 — password shorter than 8 characters rejected
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("short_pw", ["abc", "1234567", "Ab1!"])
def test_short_password_rejected(short_pw):
    data = {**VALID_DATA, "password": short_pw}
    with pytest.raises(ValueError, match="8 characters"):
        register_user(data)


# ---------------------------------------------------------------------------
# AC7 — set_password called (bcrypt hash stored, never plaintext)
# ---------------------------------------------------------------------------

@patch("app.services.auth_service.db")
def test_password_is_hashed_not_stored_plaintext(mock_db):
    with patch("app.services.auth_service.User") as MockUser:
        instance = MagicMock()
        instance.to_public_dict.return_value = {"id": 1}
        MockUser.return_value = instance

        register_user(VALID_DATA)

        # set_password must be called — bcrypt happens inside User.set_password
        instance.set_password.assert_called_once_with("SecurePass1")
        # Direct assignment to password_hash should NOT have been made by the service
        assert instance.password_hash != "SecurePass1"