from mysql.connector import IntegrityError, errorcode

from ...db import get_db


class DuplicateEmailError(Exception):
    """The users table already contains this email."""


class UnknownGenreError(ValueError):
    """At least one selected genre no longer exists."""


def create_user(email, display_name, password_hash):
    connection = get_db()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO users (email, display_name, password_hash, role)
                VALUES (%s, %s, %s, 'user')
                """,
                (email, display_name, password_hash),
            )
            user_id = cursor.lastrowid
        connection.commit()
    except IntegrityError as error:
        connection.rollback()
        if error.errno == errorcode.ER_DUP_ENTRY:
            raise DuplicateEmailError from error
        raise
    except Exception:
        connection.rollback()
        raise
    return user_id


def find_user_for_login(email):
    with get_db().cursor(dictionary=True) as cursor:
        cursor.execute(
            "SELECT id, password_hash FROM users WHERE email = %s", (email,)
        )
        return cursor.fetchone()


def get_user_by_id(user_id):
    with get_db().cursor(dictionary=True) as cursor:
        cursor.execute(
            "SELECT id, display_name, role FROM users WHERE id = %s", (user_id,)
        )
        return cursor.fetchone()


def get_profile(user_id):
    with get_db().cursor(dictionary=True) as cursor:
        cursor.execute(
            "SELECT display_name, email FROM users WHERE id = %s", (user_id,)
        )
        return cursor.fetchone()


def list_genres():
    with get_db().cursor(dictionary=True) as cursor:
        cursor.execute("SELECT id, name FROM genres ORDER BY name, id")
        return cursor.fetchall()


def get_favourite_genre_ids(user_id):
    """Return the saved genre IDs for the user specified by the caller."""
    with get_db().cursor() as cursor:
        cursor.execute(
            "SELECT genre_id FROM user_genres WHERE user_id = %s ORDER BY genre_id",
            (user_id,),
        )
        return [genre_id for (genre_id,) in cursor.fetchall()]


def update_display_name(user_id, display_name):
    connection = get_db()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE users SET display_name = %s WHERE id = %s",
                (display_name, user_id),
            )
        connection.commit()
    except Exception:
        connection.rollback()
        raise


def replace_favourite_genres(user_id, genre_ids):
    connection = get_db()
    try:
        with connection.cursor() as cursor:
            # Serialize concurrent saves for the same user.
            cursor.execute("SELECT id FROM users WHERE id = %s FOR UPDATE", (user_id,))
            cursor.fetchone()
            if genre_ids:
                # Only the number of placeholders is dynamic. IDs are bound separately.
                placeholders = ", ".join(["%s"] * len(genre_ids))
                cursor.execute(
                    f"SELECT id FROM genres WHERE id IN ({placeholders}) FOR SHARE",
                    tuple(genre_ids),
                )
                found_ids = {genre_id for (genre_id,) in cursor.fetchall()}
                if found_ids != set(genre_ids):
                    raise UnknownGenreError

            cursor.execute("DELETE FROM user_genres WHERE user_id = %s", (user_id,))
            if genre_ids:
                cursor.executemany(
                    "INSERT INTO user_genres (user_id, genre_id) VALUES (%s, %s)",
                    [(user_id, genre_id) for genre_id in genre_ids],
                )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
