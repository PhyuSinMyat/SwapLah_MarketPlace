def test_password_hashing():
    from app.models import User
    u = User(student_id="123", email="test@nyp.edu.sg")
    u.set_password("securepass")
    assert u.check_password("securepass")
    assert not u.check_password("wrongpass")
