"""Validation utilities for SwapLah."""
from app.models import CATEGORIES, CONDITIONS


def validate_email(email):
    """Check that email is an NYP email address."""
    return email.endswith('@nyp.edu.sg')


def validate_registration(data):
    """Validate registration form data. Returns (ok, error_message)."""
    required = ['student_id', 'first_name', 'last_name',
                'display_name', 'email', 'contact_number', 'password']
    for field in required:
        if not data.get(field):
            return False, f'{field} is required'
    if not validate_email(data['email']):
        return False, 'Only NYP email addresses are accepted'
    if len(data['password']) < 8:
        return False, 'Password must be at least 8 characters'
    return True, None


def validate_listing(data):
    """Validate listing form data. Returns (ok, error_message)."""
    required = ['title', 'description', 'price', 'category', 'condition']
    for field in required:
        if not data.get(field):
            return False, f'{field} is required'
    if data['category'] not in CATEGORIES:
        return False, 'Invalid category'
    if data['condition'] not in CONDITIONS:
        return False, 'Invalid condition'
    return True, None