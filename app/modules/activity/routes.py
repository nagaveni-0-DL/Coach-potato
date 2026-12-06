from flask import abort, flash, redirect, render_template, request, session, url_for

from . import bp
from . import queries


def _require_user_id():
    user_id = session.get("user_id")
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id < 1:
        abort(401)
    return user_id


@bp.get("/")
def index():
    user_id = _require_user_id()
    return render_template(
        "activity/index.html",
        watchlist=queries.list_watchlist(user_id),
        available_movies=queries.list_active_movies(),
    )


@bp.get("/recommendations")
def recommendations():
    user_id = _require_user_id()
    return render_template(
        "activity/recommendations.html",
        recommendations=queries.list_recommendations(user_id),
    )


@bp.get("/statistics")
def statistics():
    user_id = _require_user_id()
    return render_template(
        "activity/statistics.html",
        statistics=queries.get_viewing_statistics(user_id),
    )


@bp.post("/watchlist")
def add_watchlist():
    user_id = _require_user_id()
    movie_id = request.form.get("movie_id", type=int)
    if movie_id is None or movie_id < 1:
        abort(400)
    if not queries.movie_is_active(movie_id):
        abort(404)

    if queries.add_to_watchlist(user_id, movie_id):
        flash("Movie added to your watchlist.", "success")
    else:
        flash("That movie is already in your watchlist.", "info")
    return redirect(url_for("activity.index"))


@bp.post("/watchlist/<int:movie_id>/remove")
def remove_watchlist(movie_id):
    user_id = _require_user_id()
    if movie_id < 1:
        abort(404)

    if queries.remove_from_watchlist(user_id, movie_id):
        flash("Movie removed from your watchlist.", "success")
    else:
        flash("That movie was not in your watchlist.", "info")
    return redirect(url_for("activity.index"))


@bp.post("/progress/<int:movie_id>")
def update_progress(movie_id):
    user_id = _require_user_id()
    if movie_id < 1:
        abort(404)

    raw_minutes = request.form.get("minutes_watched")
    try:
        minutes_watched = int(raw_minutes, 10)
    except (TypeError, ValueError):
        flash("Enter viewing progress as a whole number of minutes.", "error")
        return redirect(url_for("activity.index"))

    try:
        queries.update_progress(user_id, movie_id, minutes_watched)
    except queries.InvalidProgressError:
        flash("Progress must be between zero and the movie runtime.", "error")
        return redirect(url_for("activity.index"))
    except queries.MovieNotFoundError:
        abort(404)

    flash("Viewing progress updated.", "success")
    return redirect(url_for("activity.index"))


@bp.post("/reviews/<int:movie_id>")
def save_review(movie_id):
    user_id = _require_user_id()
    if movie_id < 1:
        abort(404)

    raw_rating = request.form.get("rating")
    try:
        rating = int(raw_rating, 10)
    except (TypeError, ValueError):
        flash("Choose a rating from 1 to 5.", "error")
        return redirect(url_for("activity.index"))

    review_text = request.form.get("review_text", "").strip() or None
    try:
        queries.save_review(user_id, movie_id, rating, review_text)
    except queries.InvalidReviewError:
        flash("Choose a rating from 1 to 5.", "error")
        return redirect(url_for("activity.index"))
    except queries.ReviewRequiresProgressError:
        flash("Start watching the movie before rating or reviewing it.", "error")
        return redirect(url_for("activity.index"))

    flash("Your rating and review were saved.", "success")
    return redirect(url_for("activity.index"))
