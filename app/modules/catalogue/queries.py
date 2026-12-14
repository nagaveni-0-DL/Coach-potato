from contextlib import contextmanager

from ...db import get_db


class MovieNotFound(ValueError):
    """The requested movie does not exist."""


class UnknownGenre(ValueError):
    """At least one submitted genre does not exist."""


def list_movies(search="", genre_id=None, *, include_inactive=False):
    conditions = [] if include_inactive else ["movie.is_active = TRUE"]
    params = []
    if search:
        escaped = search.replace("!", "!!").replace("%", "!%").replace("_", "!_")
        conditions.append("movie.title LIKE %s ESCAPE '!'")
        params.append(f"%{escaped}%")
    if genre_id is not None:
        conditions.append(
            "EXISTS (SELECT 1 FROM movie_genres AS link "
            "WHERE link.movie_id = movie.id AND link.genre_id = %s)"
        )
        params.append(genre_id)

    where = "WHERE " + " AND ".join(conditions) if conditions else ""
    with get_db().cursor(dictionary=True) as cursor:
        cursor.execute(
            f"""
            SELECT movie.id, movie.title, movie.release_year,
                   movie.runtime_minutes, movie.is_active, movie.poster_url
            FROM movies AS movie
            {where}
            ORDER BY movie.title, movie.id
            """,
            tuple(params),
        )
        return cursor.fetchall()


def get_movie(movie_id, *, include_inactive=False):
    with get_db().cursor(dictionary=True) as cursor:
        cursor.execute(
            """
            SELECT id, title, release_year, runtime_minutes, synopsis, is_active, poster_url
            FROM movies
            WHERE id = %s AND (is_active = TRUE OR %s)
            """,
            (movie_id, include_inactive),
        )
        return cursor.fetchone()


def list_genres(movie_id=None):
    with get_db().cursor(dictionary=True) as cursor:
        if movie_id is None:
            cursor.execute("SELECT id, name FROM genres ORDER BY name, id")
        else:
            cursor.execute(
                """
                SELECT genre.id, genre.name FROM genres AS genre
                JOIN movie_genres AS link ON link.genre_id = genre.id
                WHERE link.movie_id = %s
                ORDER BY genre.name, genre.id
                """,
                (movie_id,),
            )
        return cursor.fetchall()


def list_movie_platforms(movie_id):
    with get_db().cursor(dictionary=True) as cursor:
        cursor.execute(
            """
            SELECT platform.name FROM platforms AS platform
            JOIN movie_platforms AS link ON link.platform_id = platform.id
            WHERE link.movie_id = %s
            ORDER BY platform.name, platform.id
            """,
            (movie_id,),
        )
        return cursor.fetchall()


@contextmanager
def _write_transaction():
    connection = get_db()
    try:
        # The Accounts loader may already have opened a read transaction.
        if not connection.in_transaction:
            connection.start_transaction()
        with connection.cursor() as cursor:
            yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise


def _lock_movie(cursor, movie_id):
    cursor.execute("SELECT id FROM movies WHERE id = %s FOR UPDATE", (movie_id,))
    if cursor.fetchone() is None:
        raise MovieNotFound


def _lock_genres(cursor, genre_ids):
    if genre_ids:
        placeholders = ", ".join(["%s"] * len(genre_ids))
        cursor.execute(
            f"SELECT id FROM genres WHERE id IN ({placeholders}) ORDER BY id FOR SHARE",
            tuple(genre_ids),
        )
        if {genre_id for (genre_id,) in cursor.fetchall()} != set(genre_ids):
            raise UnknownGenre


def _insert_genres(cursor, movie_id, genre_ids):
    if genre_ids:
        cursor.executemany(
            "INSERT INTO movie_genres (movie_id, genre_id) VALUES (%s, %s)",
            [(movie_id, genre_id) for genre_id in genre_ids],
        )


def create_movie(title, release_year, synopsis, runtime_minutes, genre_ids):
    with _write_transaction() as cursor:
        _lock_genres(cursor, genre_ids)
        cursor.execute(
            """
            INSERT INTO movies (title, release_year, synopsis, runtime_minutes)
            VALUES (%s, %s, %s, %s)
            """,
            (title, release_year, synopsis, runtime_minutes),
        )
        movie_id = cursor.lastrowid
        _insert_genres(cursor, movie_id, genre_ids)
        return movie_id


def update_movie(movie_id, title, release_year, synopsis, genre_ids):
    with _write_transaction() as cursor:
        _lock_movie(cursor, movie_id)
        _lock_genres(cursor, genre_ids)
        cursor.execute(
            "UPDATE movies SET title = %s, release_year = %s, synopsis = %s WHERE id = %s",
            (title, release_year, synopsis, movie_id),
        )
        cursor.execute("DELETE FROM movie_genres WHERE movie_id = %s", (movie_id,))
        _insert_genres(cursor, movie_id, genre_ids)


def correct_runtime(movie_id, runtime_minutes):
    with _write_transaction() as cursor:
        # Activity locks the same movie before validating progress.
        _lock_movie(cursor, movie_id)
        cursor.execute(
            "UPDATE movies SET runtime_minutes = %s WHERE id = %s",
            (runtime_minutes, movie_id),
        )
        cursor.execute(
            """
            UPDATE watch_history SET minutes_watched = %s
            WHERE movie_id = %s AND minutes_watched > %s
            """,
            (runtime_minutes, movie_id, runtime_minutes),
        )


def set_active(movie_id, active):
    with _write_transaction() as cursor:
        _lock_movie(cursor, movie_id)
        cursor.execute("UPDATE movies SET is_active = %s WHERE id = %s", (active, movie_id))
