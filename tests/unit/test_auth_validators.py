"""Unit tests for app/auth/validators.py.

Pure-function tests — no Flask app context or database needed.
"""

from app.auth.validators import (
    validate_registration,
    reject_immutable_fields,
    profile_validation_errors,
    validate_profile_update,
)


VALID_REGISTER = {
    'student_id': 'S1234567',
    'first_name': 'Test',
    'last_name': 'User',
    'display_name': 'TestUser',
    'email': 'test.user@mymail.nyp.edu.sg',
    'contact_number': '91234567',
    'password': 'password123',
}


# ---------------------------------------------------------------------------
# validate_registration — US-01
# ---------------------------------------------------------------------------

def test_valid_registration_returns_no_error():
    assert validate_registration(VALID_REGISTER) == (None, None)


def test_registration_requires_all_fields():
    for field in VALID_REGISTER:
        payload = dict(VALID_REGISTER, **{field: ''})
        error, status = validate_registration(payload)
        assert error == f'{field} is required'
        assert status == 400


def test_registration_rejects_non_nyp_email():
    payload = dict(VALID_REGISTER, email='test.user@gmail.com')
    error, status = validate_registration(payload)
    assert error == 'Only NYP email addresses (@mymail.nyp.edu.sg) are accepted.'
    assert status == 400


def test_registration_rejects_short_password():
    payload = dict(VALID_REGISTER, password='short')
    error, status = validate_registration(payload)
    assert error == 'Password must be at least 8 characters.'
    assert status == 400


def test_registration_rejects_short_contact_number():
    payload = dict(VALID_REGISTER, contact_number='123')
    error, status = validate_registration(payload)
    assert error == 'Contact Number must be at least 8 digits.'
    assert status == 400


def test_registration_contact_number_allows_non_digit_formatting():
    payload = dict(VALID_REGISTER, contact_number='+65 9123-4567')
    assert validate_registration(payload) == (None, None)


# ---------------------------------------------------------------------------
# reject_immutable_fields — US-21/US-44
# ---------------------------------------------------------------------------

def test_reject_immutable_allows_editable_fields():
    data = {'display_name': 'New Name', 'contact_number': '91234567'}
    assert reject_immutable_fields(data) is None


def test_reject_immutable_blocks_email():
    assert reject_immutable_fields({'email': 'new@mymail.nyp.edu.sg'}) == (
        'Email and Student ID cannot be modified.'
    )


def test_reject_immutable_blocks_student_id():
    assert reject_immutable_fields({'student_id': 'S9999999'}) == (
        'Email and Student ID cannot be modified.'
    )


def test_reject_immutable_blocks_role():
    assert reject_immutable_fields({'role': 'admin'}) == 'role cannot be modified.'


def test_reject_immutable_blocks_password_hash():
    assert reject_immutable_fields({'password_hash': 'x'}) == (
        'password_hash cannot be modified.'
    )


# ---------------------------------------------------------------------------
# profile_validation_errors — US-21/US-44
# ---------------------------------------------------------------------------

def test_profile_errors_rejects_non_dict_body():
    errors = profile_validation_errors(None)
    assert errors == {'body': 'Request body must be a JSON object.'}


def test_profile_errors_partial_update_requires_only_display_and_contact():
    errors = profile_validation_errors({'display_name': 'New Name', 'contact_number': '91234567'})
    assert errors == {}


def test_profile_errors_partial_update_missing_display_name():
    errors = profile_validation_errors({'contact_number': '91234567'})
    assert errors == {'display_name': 'Display Name is required.'}


def test_profile_errors_rejects_blank_present_field():
    errors = profile_validation_errors({'display_name': '   ', 'contact_number': '91234567'})
    assert errors == {'display_name': 'Display Name is required.'}


def test_profile_errors_full_update_requires_all_fields():
    errors = profile_validation_errors({}, require_all_fields=True)
    assert set(errors) == {'first_name', 'last_name', 'display_name', 'contact_number'}


def test_profile_errors_rejects_overlong_display_name():
    data = {'display_name': 'x' * 51, 'contact_number': '91234567'}
    errors = profile_validation_errors(data)
    assert errors['display_name'] == 'Display Name must not exceed 50 characters.'


def test_profile_errors_rejects_invalid_contact_number():
    data = {'display_name': 'Name', 'contact_number': '12345678'}
    errors = profile_validation_errors(data)
    assert errors['contact_number'] == 'Invalid contact number.'


def test_profile_errors_accepts_valid_sg_mobile_number():
    data = {'display_name': 'Name', 'contact_number': '81234567'}
    errors = profile_validation_errors(data)
    assert 'contact_number' not in errors


# ---------------------------------------------------------------------------
# validate_profile_update — US-21
# ---------------------------------------------------------------------------

def test_validate_profile_update_valid_payload():
    data = {
        'first_name': 'Test', 'last_name': 'User',
        'display_name': 'Name', 'contact_number': '91234567',
    }
    assert validate_profile_update(data) == (None, None)


def test_validate_profile_update_returns_first_error_and_400():
    error, status = validate_profile_update({})
    assert status == 400
    assert error is not None
