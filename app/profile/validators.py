"""Profile field validation helpers (US-05).

All functions are pure (no I/O) and designed for easy unit testing.
"""

CONTACT_NUMBER_MIN_DIGITS = 8


def validate_display_name(display_name: str) -> tuple[bool, str]:
    """Validate that *display_name* is a non-empty string.

    Returns:
        (True, "")           — valid
        (False, "<reason>")  — invalid
    """
    if not isinstance(display_name, str):
        return False, "Display name must be a string."
    if not display_name.strip():
        return False, "Display name cannot be blank."
    return True, ""


def validate_contact_number(contact_number: str) -> tuple[bool, str]:
    """Validate that *contact_number* is numeric and at least 8 digits long.

    Leading zeros are preserved (e.g. Singaporean numbers starting with 0).

    Returns:
        (True, "")           — valid
        (False, "<reason>")  — invalid
    """
    if not isinstance(contact_number, str):
        return False, "Contact number must be a string."

    stripped = contact_number.strip()

    if not stripped or not stripped.isdigit():
        return False, "Contact number must contain digits only."

    if len(stripped) < CONTACT_NUMBER_MIN_DIGITS:
        return (
            False,
            f"Contact number must be at least {CONTACT_NUMBER_MIN_DIGITS} digits.",
        )

    return True, ""


def enforce_immutable_fields(
    payload: dict, current_email: str, current_student_id: str
) -> tuple[bool, str]:
    """Reject any payload that attempts to change Email or Student ID.

    Returns:
        (True, "")           — safe payload
        (False, "<reason>")  — attempted modification of immutable field
    """
    if "email" in payload and payload["email"] != current_email:
        return False, "Email cannot be modified."
    if "student_id" in payload and payload["student_id"] != current_student_id:
        return False, "Student ID cannot be modified."
    return True, ""


def check_profile_ownership(
    session_user_id: int, target_user_id: int
) -> tuple[bool, str]:
    """Verify the session user owns the profile being updated.

    Returns:
        (True, "")           — ownership confirmed
        (False, "<reason>")  — cross-user access detected
    """
    if session_user_id != target_user_id:
        return False, "You are not authorised to update another user's profile."
    return True, ""
