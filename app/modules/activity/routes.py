from flask import abort, flash, g, redirect, render_template, request, url_for

from ...csrf import csrf_required
from ..accounts.auth import login_required
from . import bp
from . import queries


def _validate_movie_id(movie_id, *, status_code):
    if (
        isinstance(movie_id, bool)
        or not isinstance(movie_id, int)
        or not 1 <= movie_id <= queries.MAX_MOVIE_ID
    ):
        abort(status_code)


@bp.get("/")
@login_required
def index():
    user_id = g.user["id"]
    return render_template(
        "activity/index.html",
        watchlist=queries.list_watchlist(user_id),
        available_movies=queries.list_active_movies(),
    )


@bp.get("/recommendations")
@login_required
def recommendations():
    user_id = g.user["id"]
    return render_template(
        "activity/recommendations.html",
        recommendations=queries.list_recommendations(user_id),
    )


@bp.get("/statistics")
@login_required
def statistics():
    user_id = g.user["id"]
    return render_template(
        "activity/statistics.html",
        statistics=queries.get_viewing_statistics(user_id),
    )


@bp.post("/watchlist")
@login_required
@csrf_required
def add_watchlist():
    user_id = g.user["id"]
    movie_id = request.form.get("movie_id", type=int)
    if movie_id is None:
        abort(400)
    _validate_movie_id(movie_id, status_code=400)

    try:
        added = queries.add_to_watchlist(user_id, movie_id)
    except queries.MovieUnavailableError:
        abort(404)

    if added:
        flash("Movie added to your watchlist.", "success")
    else:
        flash("That movie is already in your watchlist.", "info")
    return redirect(url_for("activity.index"))


@bp.post("/watchlist/<int:movie_id>/remove")
@login_required
@csrf_required
def remove_watchlist(movie_id):
    user_id = g.user["id"]
    _validate_movie_id(movie_id, status_code=404)

    if queries.remove_from_watchlist(user_id, movie_id):
        flash("Movie removed from your watchlist.", "success")
    else:
        flash("That movie was not in your watchlist.", "info")
    return redirect(url_for("activity.index"))


@bp.post("/progress/<int:movie_id>")
@login_required
@csrf_required
def update_progress(movie_id):
    user_id = g.user["id"]
    _validate_movie_id(movie_id, status_code=404)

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
@login_required
@csrf_required
def save_review(movie_id):
    user_id = g.user["id"]
    _validate_movie_id(movie_id, status_code=404)

    raw_rating = request.form.get("rating")
    try:
        rating = int(raw_rating, 10)
    except (TypeError, ValueError):
        flash("Choose a rating from 1 to 5.", "error")
        return redirect(url_for("activity.index"))

    review_text = request.form.get("review_text", "").strip()
    if not review_text:
        flash("Enter a review before saving.", "error")
        return redirect(url_for("activity.index"))
    if len(review_text.encode("utf-8")) > queries.MAX_REVIEW_TEXT_BYTES:
        flash("Your review is too long. Keep it within 65,535 UTF-8 bytes.", "error")
        return redirect(url_for("activity.index"))

    try:
        queries.save_review(user_id, movie_id, rating, review_text)
    except queries.MovieNotFoundError:
        abort(404)
    except queries.InvalidReviewError:
        flash("Choose a rating from 1 to 5.", "error")
        return redirect(url_for("activity.index"))
    except queries.InvalidReviewTextError:
        flash(
            "Enter a non-empty review within 65,535 UTF-8 bytes.", "error"
        )
        return redirect(url_for("activity.index"))
    except queries.ReviewRequiresProgressError:
        flash("Start watching the movie before rating or reviewing it.", "error")
        return redirect(url_for("activity.index"))

    flash("Your rating and review were saved.", "success")
    return redirect(url_for("activity.index"))
