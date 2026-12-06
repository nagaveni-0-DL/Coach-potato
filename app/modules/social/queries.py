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