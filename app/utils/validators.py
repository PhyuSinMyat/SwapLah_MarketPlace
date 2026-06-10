from app.models import CATEGORIES, CONDITIONS

VALID_SORT_OPTIONS = ["price_asc", "price_desc", "date_desc", "date_asc"]


def validate_email(email):
    """Check that email is an NYP email address."""
    return email.endswith("@nyp.edu.sg") or email.endswith("@student.nyp.edu.sg")


def validate_registration(data):
    """Validate registration form data. Returns a list of error messages."""
    errors = []
    required = [
        "student_id", "first_name", "last_name",
        "display_name", "email", "contact_number", "password",
    ]
    for field in required:
        if not data.get(field):
            errors.append(f"{field} is required")
    if data.get("email") and not validate_email(data["email"]):
        errors.append("Only NYP email addresses are accepted")
    if data.get("password") and len(data["password"]) < 8:
        errors.append("Password must be at least 8 characters")
    return errors


def validate_listing(data):
    """Validate listing form data. Returns a list of error messages."""
    errors = []
    required = ["title", "description", "price", "category", "condition"]
    for field in required:
        if not data.get(field):
            errors.append(f"{field} is required")
    if data.get("category") and data["category"] not in CATEGORIES:
        errors.append(
            f"Invalid category. Valid categories are: {', '.join(CATEGORIES)}"
        )
    if data.get("condition") and data["condition"] not in CONDITIONS:
        errors.append(
            f"Invalid condition. Valid conditions are: {', '.join(CONDITIONS)}"
        )
    return errors


def validate_sort(sort_value):
    """Validate sort parameter. Returns error string or None."""
    if sort_value and sort_value not in VALID_SORT_OPTIONS:
        return (
            f"Invalid sort value. Valid options are: "
            f"{', '.join(VALID_SORT_OPTIONS)}"
        )
    return None