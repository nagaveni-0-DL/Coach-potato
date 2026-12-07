from mysql.connector import IntegrityError, errorcode

from ...db import get_db


class DuplicateEmailError(Exception):
    """The users table already contains this email."""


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
