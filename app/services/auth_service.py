import re
from sqlalchemy.exc import IntegrityError
from app.models.user import User
from app import db

NYP_EMAIL_SUFFIX = "@mymail.nyp.edu.sg"
MIN_PASSWORD_LEN = 8
MIN_CONTACT_LEN  = 8


# ---------------------------------------------------------------------------
# Validators
# ---------------------------------------------------------------------------

def _validate_nyp_email(email: str) -> None:
    """AC4 — only NYP addresses accepted."""
    if not email or not email.lower().endswith(NYP_EMAIL_SUFFIX):
        raise ValueError(
            f"Only NYP email addresses ({NYP_EMAIL_SUFFIX}) are accepted."
        )


def _validate_required_fields(data: dict) -> None:
    """AC5 — all fields must be present and non-blank."""
    required = [
        "student_id", "first_name", "last_name",
        "display_name", "email", "contact_number", "password",
    ]
    for field in required:
        if not data.get(field, "").strip():
            if field == "email":
                raise ValueError(
                    f"Only NYP email addresses ({NYP_EMAIL_SUFFIX}) are accepted."
                )
            label = field.replace("_", " ").capitalize()
            raise ValueError(f"{label} is required.")


def _validate_password(password: str) -> None:
    """AC6 — minimum 8 characters."""
    if len(password) < MIN_PASSWORD_LEN:
        raise ValueError("Password must be at least 8 characters.")


def _validate_contact(contact: str) -> None:
    """AC5 — contact number must be at least 8 digits."""
    digits = re.sub(r"\D", "", contact)
    if len(digits) < MIN_CONTACT_LEN:
        raise ValueError("Contact Number must contain at least 8 digits.")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def register_user(data: dict) -> dict:
    """
    Validate input and create a new user.

    Raises:
        ValueError   – validation failure (→ 400)
        RuntimeError – duplicate email or student_id (→ 409)
    """
    # AC5 — check all fields present first
    _validate_required_fields(data)

    email      = data["email"].strip().lower()
    student_id = data["student_id"].strip().upper()
    password   = data["password"]

    _validate_nyp_email(email)       # AC4
    _validate_password(password)     # AC6
    _validate_contact(data["contact_number"])  # AC5

    user = User(
        student_id     = student_id,
        first_name     = data["first_name"].strip(),
        last_name      = data["last_name"].strip(),
        display_name   = data["display_name"].strip(),
        email          = email,
        contact_number = data["contact_number"].strip(),
    )
    user.set_password(password)      # AC1, AC7 — stores bcrypt hash only

    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        err = str(exc.orig).lower()
        if "email" in err:
            raise RuntimeError("An account with this email already exists.")     # AC2
        if "student_id" in err:
            raise RuntimeError("This Student ID is already registered.")         # AC3
        raise RuntimeError("Registration failed due to a conflict.")

    return user.to_public_dict()