from flask import Blueprint

from .auth import load_current_user

bp = Blueprint(
    "accounts",
    __name__,
    url_prefix="/account",
    template_folder="templates",
    static_folder="static",
)

bp.before_app_request(load_current_user)

from . import routes
