import re
import secrets

from flask import flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from ...csrf import csrf_required
from . import bp
from .queries import DuplicateEmailError, create_user, find_user_for_login


EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+")
DUMMY_PASSWORD_HASH = generate_password_hash(secrets.token_urlsafe(32), method="scrypt")


@bp.get("/")
def index():
    return render_template("accounts/index.html")


def valid_email(email):
    return len(email) <= 254 and EMAIL_PATTERN.fullmatch(email) is not None


@bp.route("/register", methods=["GET", "POST"])
@csrf_required
def register():
    if g.user is not None:
        return redirect(url_for("home"), code=303)
    if request.method in {"GET", "HEAD"}:
        return render_template("accounts/register.html")

    display_name = request.form.get("display_name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirmation = request.form.get("confirm_password", "")
    errors = []

    if not 1 <= len(display_name) <= 80:
        errors.append("Enter a display name between 1 and 80 characters.")
    if not valid_email(email):
        errors.append("Enter a valid email address of up to 254 characters.")
    if not 15 <= len(password) <= 128:
        errors.append("Choose a password between 15 and 128 characters.")
    if password != confirmation:
        errors.append("The passwords do not match.")

    form = {"display_name": display_name, "email": email}
    if errors:
        return render_template("accounts/register.html", form=form, errors=errors), 400

    password_hash = generate_password_hash(password, method="scrypt")
    try:
        create_user(email, display_name, password_hash)
    except DuplicateEmailError:
        errors.append("An account could not be created with that email.")
        return render_template("accounts/register.html", form=form, errors=errors), 409

    flash("Account created. Sign in with your email and password.")
    return redirect(url_for("accounts.login"), code=303)


@bp.route("/login", methods=["GET", "POST"])
@csrf_required
def login():
    if g.user is not None:
        return redirect(url_for("home"), code=303)
    if request.method in {"GET", "HEAD"}:
        return render_template("accounts/login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    if valid_email(email) and 1 <= len(password) <= 128:
        user = find_user_for_login(email)
        password_hash = user["password_hash"] if user is not None else DUMMY_PASSWORD_HASH
        matches = check_password_hash(password_hash, password)
        if matches and user is not None:
            session.clear()
            session["user_id"] = user["id"]
            return redirect(url_for("home"), code=303)

    return render_template(
        "accounts/login.html", email=email, error="Invalid email or password."
    ), 401


@bp.post("/logout")
@csrf_required
def logout():
    session.clear()
    return redirect(url_for("home"), code=303)
