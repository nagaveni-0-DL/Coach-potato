"""Parameterized SQL queries for the social module."""


def get_active_movies(connection):
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT id, title, release_year, runtime_minutes
            FROM movies
            WHERE is_active = TRUE
            ORDER BY title
        """)
        return cursor.fetchall()
    finally:
        cursor.close()


def get_platforms(connection):
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT id, name, website_url
            FROM platforms
            ORDER BY name
        """)
        return cursor.fetchall()
    finally:
        cursor.close()


def get_watch_parties(connection):
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                wp.id,
                wp.title,
                wp.room_code,
                wp.max_members,
                wp.scheduled_at,
                m.title AS movie_title,
                COUNT(pm.user_id) AS member_count
            FROM watch_parties wp
            JOIN movies m ON wp.movie_id = m.id
            LEFT JOIN party_members pm ON wp.id = pm.party_id
            WHERE wp.status = 'scheduled'
            GROUP BY
                wp.id, wp.title, wp.room_code,
                wp.max_members, wp.scheduled_at, m.title
            ORDER BY wp.scheduled_at
        """)
        return cursor.fetchall()
    finally:
        cursor.close()


def get_movie_by_id(connection, movie_id):
    """Return a movie by ID."""
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT id, title, is_active
            FROM movies
            WHERE id = %s
        """, (movie_id,))
        return cursor.fetchone()
    finally:
        cursor.close()


def create_watch_party(
    connection,
    host_user_id,
    movie_id,
    title,
    room_code,
    max_members,
    scheduled_at,
):
    """Create a watch party and add its host as a member."""
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO watch_parties
            (host_user_id, movie_id, title, room_code,
             max_members, status, scheduled_at)
            VALUES (%s, %s, %s, %s, %s, 'scheduled', %s)
        """, (
            host_user_id,
            movie_id,
            title,
            room_code,
            max_members,
            scheduled_at,
        ))

        party_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO party_members (party_id, user_id)
            VALUES (%s, %s)
        """, (party_id, host_user_id))

        connection.commit()
        return party_id

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()


def get_party_by_room_code(connection, room_code):
    """Find a watch party using its room code."""
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                wp.id,
                wp.room_code,
                wp.max_members,
                wp.status,
                wp.scheduled_at,
                COUNT(pm.user_id) AS member_count
            FROM watch_parties wp
            LEFT JOIN party_members pm
                ON wp.id = pm.party_id
            WHERE wp.room_code = %s
            GROUP BY
                wp.id,
                wp.room_code,
                wp.max_members,
                wp.status,
                wp.scheduled_at
        """, (room_code,))

        return cursor.fetchone()

    finally:
        cursor.close()


def add_party_member(connection, party_id, user_id):
    """Add a user to a watch party."""
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO party_members (party_id, user_id)
            VALUES (%s, %s)
        """, (party_id, user_id))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()

def is_party_member(connection, party_id, user_id):
    """Check whether a user has already joined a watch party."""
    cursor = connection.cursor()

    try:
        cursor.execute("""
            SELECT 1
            FROM party_members
            WHERE party_id = %s AND user_id = %s
        """, (party_id, user_id))

        return cursor.fetchone() is not None

    finally:
        cursor.close()
def get_party_by_id(connection, party_id):
    """Get watch party details."""
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT id, host_user_id, status, scheduled_at
            FROM watch_parties
            WHERE id = %s
        """, (party_id,))

        return cursor.fetchone()

    finally:
        cursor.close()


def reschedule_watch_party(connection, party_id, host_user_id, scheduled_at):
    """Reschedule a watch party."""
    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE watch_parties
            SET scheduled_at = %s
            WHERE id = %s
              AND host_user_id = %s
              AND status = 'scheduled'
        """, (scheduled_at, party_id, host_user_id))

        connection.commit()
        return cursor.rowcount

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()


def cancel_watch_party(connection, party_id, host_user_id):
    """Cancel a watch party."""
    cursor = connection.cursor()

    try:
        cursor.execute("""
            UPDATE watch_parties
            SET status = 'cancelled'
            WHERE id = %s
              AND host_user_id = %s
              AND status = 'scheduled'
        """, (party_id, host_user_id))

        connection.commit()
        return cursor.rowcount

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
def add_subscription(connection, user_id, platform_id):
    """Add a streaming platform subscription."""
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO subscriptions (user_id, platform_id)
            VALUES (%s, %s)
        """, (user_id, platform_id))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()


def get_user_subscriptions(connection, user_id):
    """Get all subscriptions of a user."""
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                s.user_id,
                s.platform_id,
                s.added_at,
                p.name AS platform_name
            FROM subscriptions s
            JOIN platforms p ON s.platform_id = p.id
            WHERE s.user_id = %s
            ORDER BY p.name
        """, (user_id,))

        return cursor.fetchall()

    finally:
        cursor.close()


def remove_subscription(connection, user_id, platform_id):
    """Remove a streaming platform subscription."""
    cursor = connection.cursor()

    try:
        cursor.execute("""
            DELETE FROM subscriptions
            WHERE user_id = %s AND platform_id = %s
        """, (user_id, platform_id))

        connection.commit()
        return cursor.rowcount

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()