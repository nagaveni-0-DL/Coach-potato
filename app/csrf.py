import secrets
from functools import wraps

from flask import abort, request, session


def csrf_token():
    """Return the token shared by forms in the current session."""
    token = session.get("_csrf_token")
    if token is None:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def csrf_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            expected = session.get("_csrf_token")
            submitted = request.form.getlist("csrf_token")
            if (
                not isinstance(expected, str)
                or not expected.isascii()
                or len(submitted) != 1
                or not submitted[0].isascii()
                or len(submitted[0]) != len(expected)
                or not secrets.compare_digest(expected, submitted[0])
            ):
                abort(400, description="Invalid form token. Reload the page and try again.")
        return view(*args, **kwargs)

    return wrapped_view
