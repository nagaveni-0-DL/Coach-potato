
from flask import render_template, request, redirect, url_for, flash
from datetime import datetime
from uuid import uuid4

from ... import db
from . import bp, queries


# Display Social Module
@bp.get("/")
def index():
    connection = db.get_db()

    movies = queries.get_active_movies(connection)
    platforms = queries.get_platforms(connection)
    parties = queries.get_watch_parties(connection)
    subscriptions = queries.get_user_subscriptions(connection, 1)

    return render_template(
        "social/index.html",
        movies=movies,
        platforms=platforms,
        parties=parties,
        subscriptions=subscriptions,
    )


# Create Watch Party
@bp.post("/create")
def create_party():
    connection = db.get_db()

    try:
        title = request.form.get("title", "").strip()
        movie_id = int(request.form.get("movie_id", 0))
        max_members = int(request.form.get("max_members", 0))

        scheduled_at = datetime.strptime(
            request.form.get("scheduled_at", ""),
            "%Y-%m-%dT%H:%M"
        )

        if not title or len(title) > 150:
            raise ValueError("Enter a valid party title.")

        if max_members < 2 or max_members > 20:
            raise ValueError("Maximum members must be between 2 and 20.")

        movie = queries.get_movie_by_id(connection, movie_id)

        if not movie or not movie["is_active"]:
            raise ValueError("Please select an active movie.")

        if scheduled_at <= datetime.now():
            raise ValueError("Choose a future date and time.")

        room_code = uuid4().hex[:12].upper()

        queries.create_watch_party(
            connection,
            1,
            movie_id,
            title,
            room_code,
            max_members,
            scheduled_at,
        )

        flash(f"Watch party created! Room code: {room_code}", "success")

    except (ValueError, TypeError) as error:
        flash(str(error), "error")

    except Exception as error:
        print("CREATE PARTY ERROR:", repr(error))
        flash("Could not create watch party. Check PowerShell for the error.", "error")

    return redirect(url_for("social.index"))


# Join Watch Party
@bp.post("/join")
def join_party():
    connection = db.get_db()

    try:
        room_code = request.form.get("room_code", "").strip().upper()

        if len(room_code) != 12:
            raise ValueError("Enter a valid 12-character room code.")

        party = queries.get_party_by_room_code(connection, room_code)

        if not party:
            raise ValueError("Watch party not found.")

        if party["status"] != "scheduled":
            raise ValueError("This watch party is not available.")

        if party["scheduled_at"] <= datetime.now():
            raise ValueError("This watch party has already started.")

        if party["member_count"] >= party["max_members"]:
            raise ValueError("This watch party is full.")

        # Temporary test participant ID
        user_id = 2

        if queries.is_party_member(connection, party["id"], user_id):
            raise ValueError("You have already joined this party.")

        queries.add_party_member(connection, party["id"], user_id)

        flash("Successfully joined the watch party!", "success")

    except (ValueError, TypeError) as error:
        flash(str(error), "error")

    except Exception as error:
        print("JOIN PARTY ERROR:", repr(error))
        flash("Could not join the watch party. Check PowerShell for the error.", "error")

    return redirect(url_for("social.index"))


# Reschedule Watch Party
@bp.post("/reschedule/<int:party_id>")
def reschedule_party(party_id):
    connection = db.get_db()

    try:
        scheduled_at = datetime.strptime(
            request.form.get("scheduled_at", ""),
            "%Y-%m-%dT%H:%M"
        )

        if scheduled_at <= datetime.now():
            raise ValueError("Choose a future date and time.")

        party = queries.get_party_by_id(connection, party_id)

        if not party:
            raise ValueError("Watch party not found.")

        if party["host_user_id"] != 1:
            raise ValueError("Only the host can reschedule this party.")

        if party["status"] != "scheduled":
            raise ValueError("Only scheduled parties can be rescheduled.")

        queries.reschedule_watch_party(
            connection, party_id, 1, scheduled_at
        )

        flash("Watch party rescheduled successfully!", "success")

    except (ValueError, TypeError) as error:
        flash(str(error), "error")

    except Exception as error:
        print("RESCHEDULE ERROR:", repr(error))
        flash("Could not reschedule the party.", "error")

    return redirect(url_for("social.index"))


# Cancel Watch Party
@bp.post("/cancel/<int:party_id>")
def cancel_party(party_id):
    connection = db.get_db()

    try:
        party = queries.get_party_by_id(connection, party_id)

        if not party:
            raise ValueError("Watch party not found.")

        if party["host_user_id"] != 1:
            raise ValueError("Only the host can cancel this party.")

        if party["status"] != "scheduled":
            raise ValueError("This party cannot be cancelled.")

        queries.cancel_watch_party(connection, party_id, 1)

        flash("Watch party cancelled successfully!", "success")

    except ValueError as error:
        flash(str(error), "error")

    except Exception as error:
        print("CANCEL ERROR:", repr(error))
        flash("Could not cancel the party.", "error")

    return redirect(url_for("social.index"))


# Add Streaming Subscription
@bp.post("/subscribe")
def subscribe():
    connection = db.get_db()

    try:
        platform_id = int(request.form.get("platform_id", 0))

        platform = next(
            (
                p for p in queries.get_platforms(connection)
                if p["id"] == platform_id
            ),
            None
        )

        if not platform:
            raise ValueError("Please select a valid platform.")

        # Temporary test user ID
        queries.add_subscription(connection, 1, platform_id)

        flash("Subscription added successfully!", "success")

    except ValueError as error:
        flash(str(error), "error")

    except Exception as error:
        print("SUBSCRIPTION ERROR:", repr(error))
        flash("Subscription already exists or could not be added.", "error")

    return redirect(url_for("social.index"))


# Remove Streaming Subscription
@bp.post("/unsubscribe/<int:platform_id>")
def unsubscribe(platform_id):
    connection = db.get_db()

    try:
        deleted = queries.remove_subscription(
            connection, 1, platform_id
        )

        if deleted:
            flash("Subscription removed successfully!", "success")
        else:
            flash("Subscription not found.", "error")

    except Exception as error:
        print("UNSUBSCRIBE ERROR:", repr(error))
        flash("Could not remove subscription.", "error")

    return redirect(url_for("social.index"))
