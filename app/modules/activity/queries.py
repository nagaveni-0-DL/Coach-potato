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
    """Raised when review text is empty or exceeds the database column limit."""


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
                   movie.runtime_minutes, watchlist.added_at,
                   COALESCE(history.minutes_watched, 0) AS minutes_watched,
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


def list_recommendations(user_id):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            WITH user_favorites AS (
                SELECT genre_id
                FROM user_genres
                WHERE user_id = %s
            ),
            favorite_count AS (
                SELECT COUNT(*) AS total
                FROM user_favorites
            ),
            genre_matches AS (
                SELECT movie_genres.movie_id,
                       COUNT(DISTINCT movie_genres.genre_id) AS match_count
                FROM movie_genres
                JOIN user_favorites
                    ON user_favorites.genre_id = movie_genres.genre_id
                GROUP BY movie_genres.movie_id
            ),
            popularity AS (
                SELECT movie_id, COUNT(DISTINCT user_id) AS viewer_count
                FROM watch_history
                WHERE minutes_watched > 0
                GROUP BY movie_id
            )
            SELECT movie.id, movie.title, movie.release_year,
                   movie.synopsis, movie.poster_url,
                   COALESCE(genre_matches.match_count, 0) AS matching_genres,
                   COALESCE(popularity.viewer_count, 0) AS popularity,
                   favorite_count.total > 0 AS has_favorite_genres
            FROM movies AS movie
            CROSS JOIN favorite_count
            LEFT JOIN genre_matches
                ON genre_matches.movie_id = movie.id
            LEFT JOIN popularity
                ON popularity.movie_id = movie.id
            WHERE movie.is_active = 1
                AND (
                    favorite_count.total = 0
                    OR COALESCE(genre_matches.match_count, 0) > 0
                )
                AND NOT EXISTS (
                    SELECT 1
                    FROM watch_history AS own_history
                    WHERE own_history.user_id = %s
                        AND own_history.movie_id = movie.id
                        AND own_history.minutes_watched > 0
                )
            ORDER BY
                CASE
                    WHEN favorite_count.total > 0
                        THEN COALESCE(genre_matches.match_count, 0)
                    ELSE 0
                END DESC,
                COALESCE(popularity.viewer_count, 0) DESC,
                movie.id
            """,
            (user_id, user_id),
        )
        return cursor.fetchall()
    finally:
        cursor.close()


def get_viewing_statistics(user_id):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT COUNT(
                       CASE WHEN history.minutes_watched > 0 THEN 1 END
                   ) AS movies_started,
                   COALESCE(
                       SUM(
                           CASE
                               WHEN history.minutes_watched > 0
                                   THEN history.minutes_watched
                               ELSE 0
                           END
                       ),
                       0
                   ) AS total_minutes_watched,
                   COUNT(
                       CASE
                           WHEN movie.runtime_minutes IS NOT NULL
                               AND movie.runtime_minutes > 0
                               AND history.minutes_watched >= movie.runtime_minutes
                               THEN 1
                       END
                   ) AS completed_movies
            FROM watch_history AS history
            JOIN movies AS movie ON movie.id = history.movie_id
            WHERE history.user_id = %s
            """,
            (user_id,),
        )
        return cursor.fetchone()
    finally:
        cursor.close()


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
        if not isinstance(review_text, str):
            raise InvalidReviewError
        review_text = review_text.strip()
        if not review_text or len(review_text.encode("utf-8")) > MAX_REVIEW_TEXT_BYTES:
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
