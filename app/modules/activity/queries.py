"""Parameterized SQL queries for activity tracking."""

import mysql.connector

from app.db import get_db


MAX_MOVIE_ID = 4_294_967_295
MAX_REVIEW_TEXT_BYTES = 65_535


class MovieNotFoundError(Exception):
    """Raised when a progress update targets a missing movie."""


class MovieUnavailableError(Exception):
    """Raised when a watchlist addition targets a missing or inactive movie."""


class InvalidProgressError(ValueError):
    """Raised when progress is not a whole number within the movie runtime."""


class InvalidReviewError(ValueError):
    """Raised when a review rating is not between one and five."""


class InvalidReviewTextError(ValueError):
    """Raised when review text exceeds the database column limit."""


class ReviewRequiresProgressError(ValueError):
    """Raised when a user has not started watching the movie."""


def _validate_movie_id(movie_id):
    if (
        isinstance(movie_id, bool)
        or not isinstance(movie_id, int)
        or not 1 <= movie_id <= MAX_MOVIE_ID
    ):
        raise ValueError("movie_id must be within the MySQL INT UNSIGNED range")


def list_watchlist(user_id):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT movie.id, movie.title, movie.release_year, movie.is_active,
                   movie.runtime_minutes, movie.poster_url, watchlist.added_at,
                   COALESCE(history.minutes_watched, 0) AS minutes_watched,
                   -- Progress at or above a positive runtime counts as completed.
                   CASE
                       WHEN movie.runtime_minutes IS NOT NULL
                           AND movie.runtime_minutes > 0
                           AND COALESCE(history.minutes_watched, 0) >= movie.runtime_minutes
                           THEN 'Completed'
                       WHEN COALESCE(history.minutes_watched, 0) = 0
                           THEN 'Not Started'
                       ELSE 'In Progress'
                   END AS completion_status,
                   review.rating, review.review_text
            FROM watchlist
            JOIN movies AS movie ON movie.id = watchlist.movie_id
            LEFT JOIN watch_history AS history
                ON history.user_id = watchlist.user_id
                AND history.movie_id = watchlist.movie_id
            LEFT JOIN reviews AS review
                ON review.user_id = watchlist.user_id
                AND review.movie_id = watchlist.movie_id
            WHERE watchlist.user_id = %s
            ORDER BY watchlist.added_at DESC, movie.title
            """,
            (user_id,),
        )
        return cursor.fetchall()
    finally:
        cursor.close()


def list_active_movies():
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT id, title, release_year
            FROM movies
            WHERE is_active = TRUE
            ORDER BY title, release_year, id
            """
        )
        return cursor.fetchall()
    finally:
        cursor.close()


def _read_activity_report(statement, user_id):
    with get_db().cursor(dictionary=True) as cursor:
        cursor.execute(statement, (user_id,))
        rows = cursor.fetchall()
        # CALL can leave a trailing status result on the shared connection.
        while cursor.nextset():
            if cursor.with_rows:
                cursor.fetchall()
        return rows


def list_recommendations(user_id):
    return _read_activity_report("CALL get_personal_movie_recommendations(%s)", user_id)


def get_viewing_statistics(user_id):
    rows = _read_activity_report("CALL get_personal_viewing_statistics(%s)", user_id)
    return rows[0] if rows else None


def movie_is_active(movie_id):
    _validate_movie_id(movie_id)
    connection = get_db()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "SELECT id FROM movies WHERE id = %s AND is_active = TRUE",
            (movie_id,),
        )
        return cursor.fetchone() is not None
    finally:
        cursor.close()


def add_to_watchlist(user_id, movie_id):
    _validate_movie_id(movie_id)
    connection = get_db()
    cursor = connection.cursor()
    try:
        if not connection.in_transaction:
            connection.start_transaction()
        cursor.execute(
            "SELECT is_active FROM movies WHERE id = %s FOR UPDATE",
            (movie_id,),
        )
        movie = cursor.fetchone()
        if movie is None or not movie[0]:
            raise MovieUnavailableError

        cursor.execute(
            """
            INSERT INTO watchlist (user_id, movie_id)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE added_at = added_at
            """,
            (user_id, movie_id),
        )
        added = cursor.rowcount == 1
        connection.commit()
        return added
    except MovieUnavailableError:
        connection.rollback()
        raise
    except mysql.connector.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


def remove_from_watchlist(user_id, movie_id):
    _validate_movie_id(movie_id)
    connection = get_db()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "DELETE FROM watchlist WHERE user_id = %s AND movie_id = %s",
            (user_id, movie_id),
        )
        removed = cursor.rowcount == 1
        connection.commit()
        return removed
    except mysql.connector.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


def update_progress(user_id, movie_id, minutes_watched):
    _validate_movie_id(movie_id)
    if isinstance(minutes_watched, bool) or not isinstance(minutes_watched, int):
        raise InvalidProgressError

    connection = get_db()
    cursor = connection.cursor()
    try:
        if not connection.in_transaction:
            connection.start_transaction()
        cursor.execute(
            "SELECT runtime_minutes FROM movies WHERE id = %s FOR UPDATE",
            (movie_id,),
        )
        movie = cursor.fetchone()
        if movie is None:
            raise MovieNotFoundError

        runtime_minutes = movie[0]
        if minutes_watched < 0 or minutes_watched > runtime_minutes:
            raise InvalidProgressError

        cursor.execute(
            """
            INSERT INTO watch_history (user_id, movie_id, minutes_watched)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE minutes_watched = %s
            """,
            (user_id, movie_id, minutes_watched, minutes_watched),
        )
        connection.commit()
    except (
        MovieNotFoundError,
        InvalidProgressError,
        mysql.connector.Error,
    ):
        connection.rollback()
        raise
    finally:
        cursor.close()


def save_review(user_id, movie_id, rating, review_text):
    _validate_movie_id(movie_id)

    connection = get_db()
    cursor = connection.cursor()
    try:
        if not connection.in_transaction:
            connection.start_transaction()
        cursor.execute(
            "SELECT id FROM movies WHERE id = %s FOR UPDATE",
            (movie_id,),
        )
        movie = cursor.fetchone()
        if movie is None:
            raise MovieNotFoundError

        cursor.execute(
            """
            SELECT minutes_watched
            FROM watch_history
            WHERE user_id = %s AND movie_id = %s
            FOR UPDATE
            """,
            (user_id, movie_id),
        )
        history = cursor.fetchone()

        if (
            isinstance(rating, bool)
            or not isinstance(rating, int)
            or not 1 <= rating <= 5
        ):
            raise InvalidReviewError
        if review_text is not None and not isinstance(review_text, str):
            raise InvalidReviewError
        if review_text is not None:
            review_text = review_text.strip() or None
        if (
            review_text is not None
            and len(review_text.encode("utf-8")) > MAX_REVIEW_TEXT_BYTES
        ):
            raise InvalidReviewTextError

        if history is None or history[0] <= 0:
            raise ReviewRequiresProgressError

        cursor.execute(
            """
            INSERT INTO reviews (user_id, movie_id, rating, review_text)
            VALUES (%s, %s, %s, %s)
            AS new_review
            ON DUPLICATE KEY UPDATE
                rating = new_review.rating,
                review_text = new_review.review_text
            """,
            (user_id, movie_id, rating, review_text),
        )
        connection.commit()
    except (
        MovieNotFoundError,
        InvalidReviewError,
        InvalidReviewTextError,
        ReviewRequiresProgressError,
        mysql.connector.Error,
    ):
        connection.rollback()
        raise
    finally:
        cursor.close()
