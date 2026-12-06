from flask import render_template
from ... import db
from . import bp, queries


@bp.get("/")
def index():
    connection = db.get_db()

    movies = queries.get_active_movies(connection)
    platforms = queries.get_platforms(connection)
    parties = queries.get_watch_parties(connection)

    return render_template(
        "social/index.html",
        movies=movies,
        platforms=platforms,
        parties=parties,
    )