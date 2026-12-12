from flask import abort, flash, g, redirect, render_template, request, url_for

from ...csrf import csrf_required
from ..accounts.auth import admin_required, login_required
from . import bp, queries


MAX_ID = 4_294_967_295
MAX_SMALLINT = 65_535
MAX_GENRE_VALUES = 128


def _scalar(values, name):
    submitted = values.getlist(name)
    if len(submitted) > 1:
        abort(400, description="Submit each field only once.")
    return submitted[0] if submitted else ""


def _integer(value, minimum, maximum):
    if (
        not 1 <= len(value) <= len(str(maximum))
        or not value.isascii()
        or not value.isdecimal()
    ):
        return None
    number = int(value)
    return number if minimum <= number <= maximum else None


def _get_movie_or_404(movie_id, *, include_inactive=False):
    if not 1 <= movie_id <= MAX_ID:
        abort(404)
    movie = queries.get_movie(movie_id, include_inactive=include_inactive)
    if movie is None:
        abort(404)
    return movie


@bp.get("/")
@login_required
def index():
    search = _scalar(request.args, "q").strip()
    genre_value = _scalar(request.args, "genre_id")
    genre_id = _integer(genre_value, 1, MAX_ID) if genre_value else None
    genres = queries.list_genres()
    error = None
    if len(search) > 255:
        error = "Search by a title of up to 255 characters."
    elif genre_value and genre_id not in {genre["id"] for genre in genres}:
        error = "Choose an available genre."

    return render_template(
        "catalogue/index.html",
        movies=[] if error else queries.list_movies(search, genre_id),
        genres=genres,
        search=search[:255],
        genre_id=genre_id,
        error=error,
        is_admin=g.user["role"] == "admin",
    ), 400 if error else 200


@bp.get("/<int:movie_id>")
@login_required
def details(movie_id):
    movie = _get_movie_or_404(movie_id)
    return render_template(
        "catalogue/details.html",
        movie=movie,
        genres=queries.list_genres(movie_id),
        platforms=queries.list_movie_platforms(movie_id),
    )


@bp.get("/admin/")
@admin_required
def admin_index():
    return render_template(
        "catalogue/admin_index.html", movies=queries.list_movies(include_inactive=True)
    )


def _read_movie_form(*, creating):
    form = {
        "title": _scalar(request.form, "title").strip(),
        "release_year": _scalar(request.form, "release_year").strip(),
        "synopsis": _scalar(request.form, "synopsis").strip(),
    }
    errors = []
    if not 1 <= len(form["title"]) <= 255:
        errors.append("Enter a title between 1 and 255 characters.")
        form["title"] = form["title"][:255]
    year = _integer(form["release_year"], 1888, MAX_SMALLINT)
    if form["release_year"] and year is None:
        errors.append("Enter a release year from 1888 to 65535, or leave it blank.")
        if len(form["release_year"]) > 5:
            form["release_year"] = ""
    if len(form["synopsis"].encode("utf-8")) > MAX_SMALLINT:
        errors.append("The synopsis must fit within 65,535 UTF-8 bytes.")
        form["synopsis"] = ""

    raw_ids = request.form.getlist("genre_ids")
    genre_ids = set()
    if len(raw_ids) > MAX_GENRE_VALUES:
        errors.append("Select up to 128 genre values.")
    else:
        for value in raw_ids:
            genre_id = _integer(value, 1, MAX_ID)
            if genre_id is None:
                errors.append("Select valid genres from the list.")
                break
            genre_ids.add(genre_id)

    runtime = None
    if creating:
        form["runtime_minutes"] = _scalar(request.form, "runtime_minutes")
        runtime = _integer(form["runtime_minutes"], 1, MAX_SMALLINT)
        if runtime is None:
            errors.append("Enter a runtime from 1 to 65535 whole minutes.")
            if len(form["runtime_minutes"]) > 5:
                form["runtime_minutes"] = ""

    metadata = (form["title"], year, form["synopsis"] or None)
    return form, metadata, runtime, sorted(genre_ids), errors


def _render_movie_form(movie=None, *, form=None, selected=None, errors=None, runtime_error=None):
    if form is None:
        form = movie or {}
    if selected is None:
        selected = {genre["id"] for genre in queries.list_genres(movie["id"])} if movie else set()
    return render_template(
        "catalogue/movie_form.html",
        movie=movie,
        form=form,
        genres=queries.list_genres(),
        selected=selected,
        errors=errors,
        runtime_error=runtime_error,
    ), 400 if errors or runtime_error else 200


@bp.route("/admin/new", methods=["GET", "POST"])
@admin_required
@csrf_required
def create_movie():
    if request.method != "POST":
        return _render_movie_form()
    form, metadata, runtime, genre_ids, errors = _read_movie_form(creating=True)
    if not errors:
        try:
            movie_id = queries.create_movie(*metadata, runtime, genre_ids)
        except queries.UnknownGenre:
            errors.append("A selected genre is unavailable. Review the list and try again.")
        else:
            flash("Movie added.")
            return redirect(url_for("catalogue.edit_movie", movie_id=movie_id), code=303)
    return _render_movie_form(form=form, selected=genre_ids, errors=errors)


@bp.route("/admin/<int:movie_id>/edit", methods=["GET", "POST"])
@admin_required
@csrf_required
def edit_movie(movie_id):
    movie = _get_movie_or_404(movie_id, include_inactive=True)
    if request.method != "POST":
        return _render_movie_form(movie)
    form, metadata, _, genre_ids, errors = _read_movie_form(creating=False)
    if not errors:
        try:
            queries.update_movie(movie_id, *metadata, genre_ids)
        except queries.UnknownGenre:
            errors.append("A selected genre is unavailable. Review the list and try again.")
        except queries.MovieNotFound:
            abort(404)
        else:
            flash("Movie details updated.")
            return redirect(url_for("catalogue.edit_movie", movie_id=movie_id), code=303)
    return _render_movie_form(movie, form=form, selected=genre_ids, errors=errors)


@bp.post("/admin/<int:movie_id>/runtime")
@admin_required
@csrf_required
def correct_runtime(movie_id):
    movie = _get_movie_or_404(movie_id, include_inactive=True)
    runtime = _integer(_scalar(request.form, "runtime_minutes"), 1, MAX_SMALLINT)
    if runtime is None:
        return _render_movie_form(
            movie, runtime_error="Enter a runtime from 1 to 65535 whole minutes."
        )
    try:
        queries.correct_runtime(movie_id, runtime)
    except queries.MovieNotFound:
        abort(404)
    flash("Runtime corrected. Viewing progress above the new runtime was adjusted.")
    return redirect(url_for("catalogue.edit_movie", movie_id=movie_id), code=303)


def _set_active(movie_id, active):
    if not 1 <= movie_id <= MAX_ID:
        abort(404)
    try:
        queries.set_active(movie_id, active)
    except queries.MovieNotFound:
        abort(404)
    flash("Movie reactivated." if active else "Movie deactivated.")
    return redirect(url_for("catalogue.admin_index"), code=303)


@bp.post("/admin/<int:movie_id>/deactivate")
@admin_required
@csrf_required
def deactivate_movie(movie_id):
    return _set_active(movie_id, False)


@bp.post("/admin/<int:movie_id>/reactivate")
@admin_required
@csrf_required
def reactivate_movie(movie_id):
    return _set_active(movie_id, True)
