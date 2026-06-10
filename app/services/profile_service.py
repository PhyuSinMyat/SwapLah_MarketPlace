from app.models.user import User


def get_profile(requesting_user_id: int, target_user_id: int) -> dict:
    """
    Return public profile data for target_user_id.

    Raises:
        PermissionError – requesting user is not the profile owner (AC5)
        LookupError     – target user does not exist
    """
    # AC5 — user may only view their own profile
    if requesting_user_id != target_user_id:
        raise PermissionError("You are not authorised to view this profile.")

    user = User.query.get(target_user_id)
    if not user:
        raise LookupError("User not found.")

    # AC1, AC2 — returns live DB data; AC3 — password_hash excluded by to_public_dict()
    return user.to_public_dict()