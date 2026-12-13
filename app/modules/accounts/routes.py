import re
import secrets

from flask import abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from ...csrf import csrf_required
from . import bp
from .auth import login_required
from .queries import (
    DuplicateEmailError,
    UnknownGenreError,
    create_user,
    find_user_for_login,
    get_favourite_genre_ids,
    get_profile,
    list_genres,
    replace_favourite_genres,
    update_display_name as save_display_name,
)


EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+")
DUMMY_PASSWORD_HASH = generate_password_hash(secrets.token_urlsafe(32), method="scrypt")
MAX_GENRE_SELECTIONS = 128
MAX_GENRE_ID = 4_294_967_295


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
        user_id = create_user(email, display_name, password_hash)
    except DuplicateEmailError:
        errors.append("An account could not be created with that email.")
        return render_template("accounts/register.html", form=form, errors=errors), 409

    session["pending_genre_setup_user_id"] = user_id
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
            user_id = user["id"]
            offer_setup = session.get("pending_genre_setup_user_id") == user_id
            session.clear()
            session["user_id"] = user_id
            if offer_setup:
                return redirect(url_for("accounts.profile", setup="1"), code=303)
            return redirect(url_for("home"), code=303)

    return render_template(
        "accounts/login.html", email=email, error="Invalid email or password."
    ), 401


@bp.post("/logout")
@csrf_required
def logout():
    session.clear()
    return redirect(url_for("home"), code=303)


def render_profile(*, setup=False, error=None, status=200):
    user_id = g.user["id"]
    account = get_profile(user_id)
    if account is None:
        session.clear()
        return redirect(url_for("accounts.login"), code=303)

    return render_template(
        "accounts/profile.html",
        account=account,
        genres=list_genres(),
        favourite_ids=set(get_favourite_genre_ids(user_id)),
        setup=setup,
        error=error,
    ), status


@bp.get("/profile")
@login_required
def profile():
    return render_profile(setup=request.args.get("setup") == "1")


@bp.post("/profile/name")
@login_required
@csrf_required
def update_display_name():
    display_name = request.form.get("display_name", "").strip()
    if not 1 <= len(display_name) <= 80:
        return render_profile(
            error="Enter a display name between 1 and 80 characters.", status=400
        )
    save_display_name(g.user["id"], display_name)
    flash("Display name updated.")
    return redirect(url_for("accounts.profile"), code=303)


@bp.post("/profile/genres")
@login_required
@csrf_required
def update_favourite_genres():
    setup = request.form.get("setup") == "1"
    values = request.form.getlist("genre_ids")
    if len(values) > MAX_GENRE_SELECTIONS:
        abort(400, description="Too many genre selections.")
    if any(
        not 1 <= len(value) <= 10
        or not value.isascii()
        or not value.isdecimal()
        or not 1 <= int(value) <= MAX_GENRE_ID
        for value in values
    ):
        return render_profile(setup=setup, error="Select valid genres.", status=400)

    genre_ids = sorted({int(value) for value in values})
    try:
        replace_favourite_genres(g.user["id"], genre_ids)
    except UnknownGenreError:
        return render_profile(
            setup=setup,
            error="A selected genre is unavailable. Review the list and try again.",
            status=400,
        )

    flash("Favourite genres updated.")
    destination = "home" if setup else "accounts.profile"
    return redirect(url_for(destination), code=303)
