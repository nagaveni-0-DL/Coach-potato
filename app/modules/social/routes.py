import re
from datetime import datetime, timedelta, timezone

from flask import flash, g, redirect, render_template, request, url_for

from ...csrf import csrf_required
from ...db import get_db
from ..accounts.auth import login_required
from . import bp, queries


MAX_ID = 4_294_967_295
INDIA_TIME = timezone(timedelta(hours=5, minutes=30), "IST")
LOCAL_SCHEDULE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}")
ROOM_CODE = re.compile(r"[0-9A-Fa-f]{12}")


def _number(field, minimum, maximum, message):
    values = request.form.getlist(field)
    if len(values) == 1 and re.fullmatch(r"[0-9]{1,10}", values[0]):
        value = int(values[0])
        if minimum <= value <= maximum:
            return value
    raise queries.SocialError(message)


def _path_id(value):
    if not 1 <= value <= MAX_ID:
        raise queries.SocialError("Invalid selection.")
    return value


def _scheduled_at():
    values = request.form.getlist("scheduled_at")
    if len(values) == 1 and LOCAL_SCHEDULE.fullmatch(values[0]):
        try:
            local = datetime.strptime(values[0], "%Y-%m-%dT%H:%M").replace(tzinfo=INDIA_TIME)
            return local.astimezone(timezone.utc).replace(tzinfo=None)
        except (ValueError, OverflowError):
            pass
    raise queries.SocialError("Enter a valid date and time in India Standard Time.")


def _submit(operation, success):
    try:
        operation()
    except queries.SocialError as error:
        flash(str(error), "error")
    else:
        flash(success, "success")
    return redirect(url_for("social.index"), code=303)


@bp.get("/")
@login_required
def index():
    connection = get_db()
    user_id = g.user["id"]
    parties = queries.get_watch_parties(connection, user_id)
    now = queries.utc_now()
    for party in parties:
        local = party["scheduled_at"].replace(tzinfo=timezone.utc).astimezone(INDIA_TIME)
        party["local_start"] = local.isoformat(timespec="minutes")
        party["can_manage"] = party["host_user_id"] == user_id and party["status"] == "scheduled"
        party["has_started"] = party["scheduled_at"] <= now
    return render_template(
        "social/index.html",
        movies=queries.get_active_movies(connection),
        platforms=queries.get_platforms(connection),
        parties=parties,
        subscriptions=queries.get_user_subscriptions(connection, user_id),
    )


@bp.post("/create")
@login_required
@csrf_required
def create_party():
    def create():
        titles = request.form.getlist("title")
        title = titles[0].strip() if len(titles) == 1 else ""
        if not 1 <= len(title) <= 120:
            raise queries.SocialError("Enter a party title of 1 to 120 characters.")
        movie_id = _number("movie_id", 1, MAX_ID, "Please select an active movie.")
        capacity = _number("max_members", 2, 20, "Maximum members must be between 2 and 20.")
        scheduled_at = _scheduled_at()
        queries.create_watch_party(get_db(), g.user["id"], movie_id, title, capacity, scheduled_at)

    return _submit(create, "Watch party created.")


@bp.post("/join")
@login_required
@csrf_required
def join_party():
    def join():
        codes = request.form.getlist("room_code")
        code = codes[0].strip() if len(codes) == 1 else ""
        if not ROOM_CODE.fullmatch(code):
            raise queries.SocialError("Enter a valid 12-character room code.")
        queries.join_watch_party(get_db(), g.user["id"], code.upper())

    return _submit(join, "Successfully joined the watch party.")


@bp.post("/reschedule/<int:party_id>")
@login_required
@csrf_required
def reschedule_party(party_id):
    def reschedule():
        selection = _path_id(party_id)
        scheduled_at = _scheduled_at()
        queries.reschedule_watch_party(get_db(), selection, g.user["id"], scheduled_at)

    return _submit(reschedule, "Watch party rescheduled.")


@bp.post("/cancel/<int:party_id>")
@login_required
@csrf_required
def cancel_party(party_id):
    def cancel():
        selection = _path_id(party_id)
        queries.finish_watch_party(get_db(), selection, g.user["id"], "cancelled")

    return _submit(cancel, "Watch party cancelled.")


@bp.post("/complete/<int:party_id>")
@login_required
@csrf_required
def complete_party(party_id):
    def complete():
        selection = _path_id(party_id)
        queries.finish_watch_party(get_db(), selection, g.user["id"], "completed")

    return _submit(complete, "Watch party completed.")


@bp.post("/subscribe")
@login_required
@csrf_required
def subscribe():
    def add():
        platform_id = _number("platform_id", 1, MAX_ID, "Please select a valid platform.")
        queries.add_subscription(get_db(), g.user["id"], platform_id)

    return _submit(add, "Subscription added.")


@bp.post("/unsubscribe/<int:platform_id>")
@login_required
@csrf_required
def unsubscribe(platform_id):
    def remove():
        selection = _path_id(platform_id)
        queries.remove_subscription(get_db(), g.user["id"], selection)

    return _submit(remove, "Subscription removed.")
