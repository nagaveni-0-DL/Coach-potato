from flask import Blueprint

bp = Blueprint(
    "accounts",
    __name__,
    url_prefix="/account",
    template_folder="templates",
    static_folder="static",
)

from . import routes
