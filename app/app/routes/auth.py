"""Authentication routes for SwapLah."""
from flask import Blueprint, request, session, redirect, url_for, render_template, flash
from app.models import db, User
from app.utils.security import hash_password, verify_password, login_required, get_current_user_id
from app.utils.validators import validate_registration

auth_bp = Blueprint("auth", __name__)


@auth_bp.before_app_request
def refresh_session():
    """Keep session permanent so it expires after inactivity timeout."""
    session.permanent = True


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Handle user registration."""
    if request.method == "GET":
        return render_template("auth/register.html")

    data = {k: v.strip() for k, v in request.form.items()}
    errors = validate_registration(data)

    if User.query.filter_by(email=data.get("email", "")).first():
        errors.append("Email already registered.")
    if User.query.filter_by(student_id=data.get("student_id", "")).first():
        errors.append("Student ID already registered.")

    if errors:
        return render_template("auth/register.html", errors=errors, data=data)

    user = User(
        student_id=data["student_id"],
        first_name=data["first_name"],
        last_name=data["last_name"],
        display_name=data["display_name"],
        email=data["email"],
        contact_number=data["contact_number"],
        password_hash=hash_password(data["password"]),
    )
    db.session.add(user)
    db.session.commit()
    flash("Account created! Please log in.", "success")
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Handle user login."""
    if request.method == "GET":
        return render_template("auth/login.html")

    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")

    user = User.query.filter_by(email=email).first()

    if not user or not verify_password(password, user.password_hash):
        return render_template("auth/login.html", error="Invalid email or password.")

    if not user.is_active:
        return render_template("auth/login.html", error="Your account has been suspended.")

    session["user_id"] = user.id
    session["display_name"] = user.display_name
    session["is_admin"] = user.is_admin

    if user.is_admin:
        return redirect(url_for("admin.dashboard"))
    return redirect(url_for("listings.index"))


@auth_bp.route("/logout")
def logout():
    """Log out the current user."""
    session.clear()
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile")
@login_required
def profile():
    """Display the current user's profile."""
    user = db.session.get(User, get_current_user_id())
    return render_template("auth/profile.html", user=user)


@auth_bp.route("/profile/edit", methods=["GET", "POST"])
@login_required
def edit_profile():
    """Edit user profile - email and student_id cannot be changed."""
    user = db.session.get(User, get_current_user_id())

    if request.method == "GET":
        return render_template("auth/edit_profile.html", user=user)

    errors = []
    first_name = request.form.get("first_name", "").strip()
    last_name = request.form.get("last_name", "").strip()
    display_name = request.form.get("display_name", "").strip()
    contact_number = request.form.get("contact_number", "").strip()

    if not all([first_name, last_name, display_name, contact_number]):
        errors.append("All fields are required.")

    if errors:
        return render_template("auth/edit_profile.html", user=user, errors=errors)

    user.first_name = first_name
    user.last_name = last_name
    user.display_name = display_name
    user.contact_number = contact_number
    db.session.commit()
    flash("Profile updated successfully.", "success")
    return redirect(url_for("auth.profile"))
