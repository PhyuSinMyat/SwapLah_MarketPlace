"""Validation utilities for SwapLah."""
from app.models import CATEGORIES, CONDITIONS


def validate_email(email):
    """Check that email is an NYP email address."""
    return email.endswith("@nyp.edu.sg")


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
        errors.append("Invalid category")
    if data.get("condition") and data["condition"] not in CONDITIONS:
        errors.append("Invalid condition")
    return errors
