from flask import Blueprint, jsonify, request, session, redirect, url_for, render_template_string
from app.services.auth_service import register_user
from app.services.profile_service import get_profile

auth_bp    = Blueprint("auth",    __name__)
profile_bp = Blueprint("profile", __name__)


# ---------------------------------------------------------------------------
# Auth guard helper
# ---------------------------------------------------------------------------

def _require_login():
    """Return (user_id, None) or (None, 401 response)."""
    user_id = session.get("user_id")
    if not user_id:
        return None, (jsonify({"error": "Unauthorised. Please log in."}), 401)
    return user_id, None


# ===========================================================================
# US-01  POST /api/register   and   GET /register
# ===========================================================================

def _render_register_page(form_data=None, errors=None):
    form_data = form_data or {}
    errors = errors or {}
    return render_template_string(
        """
        <html>
        <body>
            <h1>Register</h1>
            <form method="post" action="/register">
                <label>Student ID <input id="student_id" name="student_id" value="{{ student_id }}"></label>
                <div data-testid="student-id-error" style="color:red">{{ errors.get('student_id', '') }}</div>

                <label>First Name <input id="first_name" name="first_name" value="{{ first_name }}"></label>
                <div data-testid="first-name-error" style="color:red">{{ errors.get('first_name', '') }}</div>

                <label>Last Name <input id="last_name" name="last_name" value="{{ last_name }}"></label>
                <div data-testid="last-name-error" style="color:red">{{ errors.get('last_name', '') }}</div>

                <label>Display Name <input id="display_name" name="display_name" value="{{ display_name }}"></label>
                <div data-testid="display-name-error" style="color:red">{{ errors.get('display_name', '') }}</div>

                <label>Email <input id="email" name="email" value="{{ email }}"></label>
                <div data-testid="email-error" style="color:red">{{ errors.get('email', '') }}</div>

                <label>Contact Number <input id="contact_number" name="contact_number" value="{{ contact_number }}"></label>
                <div data-testid="contact-number-error" style="color:red">{{ errors.get('contact_number', '') }}</div>

                <label>Password <input id="password" type="password" name="password"></label>
                <div data-testid="password-error" style="color:red">{{ errors.get('password', '') }}</div>

                <button type="submit">Register</button>
            </form>
        </body>
        </html>
        """,
        **form_data,
        errors=errors,
    )


@auth_bp.route("/register", methods=["GET", "POST"])
def register_page():
    """AC8 — redirect already-authenticated users away from /register."""
    if session.get("user_id"):
        return redirect(url_for("auth.dashboard"))

    if request.method == "POST":
        data = request.form.to_dict() if request.form else request.get_json(silent=True) or {}
        try:
            register_user(data)
            return redirect(url_for("auth.login_page"))
        except RuntimeError as exc:
            errors = {"email": str(exc) if "email" in str(exc).lower() else ""}
            return _render_register_page(data, errors), 400
        except ValueError as exc:
            message = str(exc)
            errors = {}
            if "email" in message.lower():
                errors["email"] = message
            elif "student id" in message.lower():
                errors["student_id"] = message
            elif "password" in message.lower():
                errors["password"] = message
            else:
                # generic field errors may map by field name
                for field in ["student_id", "first_name", "last_name", "display_name", "email", "contact_number", "password"]:
                    if field.replace("_", " ") in message.lower():
                        errors[field] = message
                        break
            return _render_register_page(data, errors), 400

    return _render_register_page()


@auth_bp.route("/api/register", methods=["POST"])
def api_register():
    """
    Create a new user account.

    AC1  — valid submission → 201, redirect hint to /login
    AC2  — duplicate email → 409
    AC3  — duplicate student_id → 409
    AC4  — non-NYP email → 400
    AC5  — blank field → 400 with field-specific message
    AC6  — short password → 400
    AC8  — already logged in → 302 (handled on GET /register)
    """
    data = request.get_json(silent=True) or {}

    try:
        user = register_user(data)
        return jsonify({
            "message": "Account created successfully. Please log in.",
            "user": user,
            "redirect": "/login",
        }), 201

    except RuntimeError as exc:
        # Duplicate email / student_id (AC2, AC3)
        return jsonify({"error": str(exc)}), 409

    except ValueError as exc:
        # Validation failures (AC4, AC5, AC6)
        return jsonify({"error": str(exc)}), 400


def _render_login_page(error=None):
    return render_template_string(
        """
        <html>
        <body>
            <h1>Login</h1>
            <form method="post" action="/login">
                <label>Email <input id="email" name="email"></label>
                <div data-testid="login-error" style="color:red">{{ error }}</div>

                <label>Password <input id="password" type="password" name="password"></label>
                <button type="submit">Login</button>
            </form>
        </body>
        </html>
        """,
        error=error or "",
    )


@auth_bp.route("/login", methods=["GET", "POST"])
def login_page():
    if request.method == "POST":
        data = request.form.to_dict() if request.form else request.get_json(silent=True) or {}
        email = data.get("email", "").strip().lower()
        password = data.get("password", "")

        from app.models.user import User
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            session["user_id"] = user.id
            return redirect(url_for("auth.dashboard"))

        return _render_login_page("Invalid credentials."), 401

    return _render_login_page()


def _render_profile_page(profile):
    return render_template_string(
        """
        <html>
        <body>
            <div data-testid="profile-container">
                <div data-testid="student-id">{{ profile.student_id }}</div>
                <div data-testid="first-name">{{ profile.first_name }}</div>
                <div data-testid="last-name">{{ profile.last_name }}</div>
                <div data-testid="display-name">{{ profile.display_name }}</div>
                <div data-testid="email">{{ profile.email }}</div>
                <div data-testid="contact-number">{{ profile.contact_number }}</div>
            </div>
        </body>
        </html>
        """,
        profile=profile,
    )


def _is_browser_request():
    user_agent = request.headers.get("User-Agent", "").lower()
    return "mozilla" in user_agent or "chrome" in user_agent or "safari" in user_agent


@profile_bp.route("/profile", methods=["GET"])
@profile_bp.route("/profile/<int:target_user_id>", methods=["GET"])
def view_profile(target_user_id: int = None):
    """
    Return the logged-in user's own profile.

    AC1  — HTTP 200 + all required fields (no password)
    AC2  — data read from DB, not cache
    AC3  — password / password_hash never included in response
    AC4  — unauthenticated → 401
    AC5  — accessing another user's profile → 403
    """
    user_id, err = _require_login()
    if err:
        if _is_browser_request():
            return redirect(url_for("auth.login_page"))
        return err                       # AC4

    # Default to own profile when no target supplied
    if target_user_id is None:
        target_user_id = user_id

    try:
        profile = get_profile(
            requesting_user_id=user_id,
            target_user_id=target_user_id,
        )
        if request.accept_mimetypes.accept_html:
            return _render_profile_page(profile)
        return jsonify({"profile": profile}), 200

    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403   # AC5

    except LookupError as exc:
        return jsonify({"error": str(exc)}), 404


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@auth_bp.route("/dashboard", methods=["GET"])
def dashboard():
    return render_template_string(
        """
        <html>
        <body>
            <h1>Dashboard</h1>
            <p>Welcome to your dashboard.</p>
        </body>
        </html>
        """
    )
