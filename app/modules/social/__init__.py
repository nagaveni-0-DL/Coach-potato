from flask import Blueprint

bp = Blueprint(
    "social",
    __name__,
    url_prefix="/social",
    template_folder="templates",
    static_folder="static",
)

from . import routes
