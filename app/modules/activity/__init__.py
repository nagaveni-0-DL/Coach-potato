from flask import Blueprint

bp = Blueprint(
    "activity",
    __name__,
    url_prefix="/activity",
    template_folder="templates",
    static_folder="static",
)

from . import routes
