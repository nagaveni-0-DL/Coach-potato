from functools import wraps

from flask import abort, g, redirect, session, url_for

from .queries import get_user_by_id


def load_current_user():
    """Load the signed-in user's current identity and role for this request."""
    g.user = None
    if "user_id" not in session:
        return

    user_id = session["user_id"]
    if type(user_id) is int and 1 <= user_id <= 4_294_967_295:
        g.user = get_user_by_id(user_id)
    if g.user is None:
        session.clear()


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("accounts.login"), code=303)
        return view(*args, **kwargs)

    return wrapped_view


def admin_required(view):
    @login_required
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped_view
