from flask import Blueprint

bp = Blueprint(
    "catalogue",
    __name__,
    url_prefix="/movies",
    template_folder="templates",
    static_folder="static",
)

from . import routes
