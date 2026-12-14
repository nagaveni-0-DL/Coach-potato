"""Database operations for private watch parties and subscriptions."""

from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4

from mysql.connector import IntegrityError, errorcode


ROOM_CODE_ATTEMPTS = 3


class SocialError(ValueError):
    """An operation rejected by a Social business rule."""


def utc_now():
    """Return UTC in the timezone-naive format used by MySQL DATETIME."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


@contextmanager
def _write_transaction(connection):
    try:
        # Accounts may have already opened a transaction while loading g.user.
        if not connection.in_transaction:
            connection.start_transaction()
        with connection.cursor(dictionary=True) as cursor:
            yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise


def get_active_movies(connection):
    with connection.cursor(dictionary=True) as cursor:
        cursor.execute(
            """
            SELECT id, title, release_year, runtime_minutes
            FROM movies
            WHERE is_active = TRUE
            ORDER BY title, id
            """
        )
        return cursor.fetchall()


def get_platforms(connection):
    with connection.cursor(dictionary=True) as cursor:
        cursor.execute("SELECT id, name FROM platforms ORDER BY name, id")
        return cursor.fetchall()


def get_watch_parties(connection, user_id):
    with connection.cursor(dictionary=True) as cursor:
        cursor.execute(
            """
            SELECT party.id, party.title, party.host_user_id, party.status,
                   CASE WHEN party.host_user_id = %s THEN party.room_code END AS room_code,
                   party.max_members, party.scheduled_at, movie.title AS movie_title,
                   movie.poster_url,
                   (SELECT COUNT(*) FROM party_members
                    WHERE party_id = party.id) AS member_count
            FROM watch_parties AS party
            JOIN movies AS movie ON movie.id = party.movie_id
            WHERE party.host_user_id = %s OR EXISTS (
                SELECT 1 FROM party_members
                WHERE party_id = party.id AND user_id = %s
            )
            ORDER BY party.scheduled_at, party.id
            """,
            (user_id, user_id, user_id),
        )
        return cursor.fetchall()


def create_watch_party(connection, host_user_id, movie_id, title, max_members, scheduled_at):
    with _write_transaction(connection) as cursor:
        # Catalogue deactivation and Activity lock this same movie primary key.
        cursor.execute("SELECT is_active FROM movies WHERE id = %s FOR UPDATE", (movie_id,))
        movie = cursor.fetchone()
        if movie is None or not movie["is_active"]:
            raise SocialError("Please select an active movie.")
        if scheduled_at <= utc_now():
            raise SocialError("Choose a future date and time.")

        for attempt in range(ROOM_CODE_ATTEMPTS):
            room_code = uuid4().hex[:12].upper()
            try:
                cursor.execute(
                    """
                    INSERT INTO watch_parties
                        (host_user_id, movie_id, title, room_code, max_members, scheduled_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (host_user_id, movie_id, title, room_code, max_members, scheduled_at),
                )
            except IntegrityError as error:
                if (
                    error.errno != errorcode.ER_DUP_ENTRY
                    or "uq_watch_parties_room_code" not in error.msg
                    or attempt == ROOM_CODE_ATTEMPTS - 1
                ):
                    raise
            else:
                break

        cursor.execute(
            "INSERT INTO party_members (party_id, user_id) VALUES (%s, %s)",
            (cursor.lastrowid, host_user_id),
        )


def join_watch_party(connection, user_id, room_code):
    with _write_transaction(connection) as cursor:
        cursor.execute(
            """
            SELECT id, status, scheduled_at, max_members
            FROM watch_parties WHERE room_code = %s FOR UPDATE
            """,
            (room_code,),
        )
        party = cursor.fetchone()
        if party is None:
            raise SocialError("Watch party not found.")
        if party["status"] != "scheduled":
            raise SocialError("This watch party is not available.")
        # A locking read sees memberships committed while this request waited
        # for the party lock, even if Accounts already established a snapshot.
        cursor.execute(
            "SELECT user_id FROM party_members WHERE party_id = %s FOR UPDATE",
            (party["id"],),
        )
        member_ids = {member["user_id"] for member in cursor.fetchall()}
        if party["scheduled_at"] <= utc_now():
            raise SocialError("This watch party has already started.")
        if user_id in member_ids:
            raise SocialError("You have already joined this party.")
        if len(member_ids) >= party["max_members"]:
            raise SocialError("This watch party is full.")

        cursor.execute(
            "INSERT INTO party_members (party_id, user_id) VALUES (%s, %s)",
            (party["id"], user_id),
        )


def _lock_hosted_party(cursor, party_id, host_user_id):
    cursor.execute(
        "SELECT host_user_id, status, scheduled_at FROM watch_parties WHERE id = %s FOR UPDATE",
        (party_id,),
    )
    party = cursor.fetchone()
    if party is None or party["host_user_id"] != host_user_id:
        raise SocialError("Watch party not found or you are not its host.")
    if party["status"] != "scheduled":
        raise SocialError("Only scheduled parties can be changed.")
    return party


def reschedule_watch_party(connection, party_id, host_user_id, scheduled_at):
    with _write_transaction(connection) as cursor:
        party = _lock_hosted_party(cursor, party_id, host_user_id)
        if scheduled_at <= utc_now():
            raise SocialError("Choose a future date and time.")
        if scheduled_at == party["scheduled_at"]:
            raise SocialError("Choose a different date or time.")
        cursor.execute(
            "UPDATE watch_parties SET scheduled_at = %s WHERE id = %s",
            (scheduled_at, party_id),
        )


def finish_watch_party(connection, party_id, host_user_id, status):
    if status not in ("cancelled", "completed"):
        raise ValueError("Invalid terminal party status.")
    with _write_transaction(connection) as cursor:
        party = _lock_hosted_party(cursor, party_id, host_user_id)
        if status == "completed" and party["scheduled_at"] > utc_now():
            raise SocialError("You can complete this party once it has started.")
        cursor.execute("UPDATE watch_parties SET status = %s WHERE id = %s", (status, party_id))


def get_user_subscriptions(connection, user_id):
    with connection.cursor(dictionary=True) as cursor:
        cursor.execute(
            """
            SELECT subscription.platform_id, platform.name AS platform_name
            FROM subscriptions AS subscription
            JOIN platforms AS platform ON platform.id = subscription.platform_id
            WHERE subscription.user_id = %s
            ORDER BY platform.name, platform.id
            """,
            (user_id,),
        )
        return cursor.fetchall()


def add_subscription(connection, user_id, platform_id):
    with _write_transaction(connection) as cursor:
        cursor.execute("SELECT id FROM platforms WHERE id = %s FOR SHARE", (platform_id,))
        if cursor.fetchone() is None:
            raise SocialError("Please select a valid platform.")
        try:
            cursor.execute(
                "INSERT INTO subscriptions (user_id, platform_id) VALUES (%s, %s)",
                (user_id, platform_id),
            )
        except IntegrityError as error:
            if error.errno == errorcode.ER_DUP_ENTRY:
                raise SocialError("You already subscribe to this platform.") from error
            raise


def remove_subscription(connection, user_id, platform_id):
    with _write_transaction(connection) as cursor:
        cursor.execute(
            "DELETE FROM subscriptions WHERE user_id = %s AND platform_id = %s",
            (user_id, platform_id),
        )
        if cursor.rowcount == 0:
            raise SocialError("Subscription not found.")
