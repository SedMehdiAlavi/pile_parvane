from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.utils import timezone

from operations.models import Room
from scheduling.models import Program, ProgramInstructor, Session
from scheduling.services.conflicts import find_session_conflicts
from scheduling.services.session_generation import build_session_candidates


def _day_slots(*, organization, date_value, duration_minutes, interval_minutes):
    if date_value.weekday() in set(organization.closed_weekdays or []):
        return []

    zone = ZoneInfo(organization.timezone)
    start = datetime.combine(date_value, organization.open_time, tzinfo=zone)
    end_limit = datetime.combine(date_value, organization.close_time, tzinfo=zone)

    slots = []
    current = start
    duration = timedelta(minutes=duration_minutes)
    step = timedelta(minutes=interval_minutes)
    while current + duration <= end_limit:
        slots.append((current, current + duration))
        current += step
    return slots


def _active_rooms(program):
    return list(
        Room.objects.filter(
            organization_id=program.organization_id,
            is_active=True,
        ).order_by("id")
    )


def _program_instructor_ids(program):
    return set(
        ProgramInstructor.objects.filter(program=program).values_list(
            "instructor_id", flat=True
        )
    )


def _score_slot(*, starts_at, room_id, preferred_start, preferred_room_id):
    local_start = starts_at.astimezone(preferred_start.tzinfo)
    preferred_minutes = preferred_start.hour * 60 + preferred_start.minute
    local_minutes = local_start.hour * 60 + local_start.minute
    time_distance = abs(local_minutes - preferred_minutes)
    room_penalty = 0 if room_id == preferred_room_id else 60
    day_distance = abs((local_start.date() - preferred_start.date()).days) * 5
    return room_penalty + time_distance + day_distance


def suggest_session_slots(
    *,
    session,
    for_makeup=False,
    days_ahead=30,
    max_results=8,
    interval_minutes=30,
    from_datetime=None,
):
    program = session.program
    organization = program.organization
    zone = ZoneInfo(organization.timezone)
    now = timezone.now().astimezone(zone)

    if for_makeup:
        if session.status != Session.Status.CANCELLED:
            raise ValidationError({"status": "فقط جلسه لغوشده قابل پیشنهاد جبرانی است."})
        requested_start = (from_datetime or now).astimezone(zone)
        search_start = max(
            requested_start,
            session.ends_at.astimezone(zone),
        )
    else:
        if session.status != Session.Status.SCHEDULED:
            raise ValidationError({"status": "فقط جلسه زمان‌بندی‌شده قابل پیشنهاد زمان است."})
        search_start = (from_datetime or session.starts_at).astimezone(zone)
        if search_start < now:
            search_start = now

    duration_minutes = max(
        1, int((session.ends_at - session.starts_at).total_seconds() // 60)
    )
    instructor_ids = set(
        session.instructor_assignments.values_list("instructor_id", flat=True)
    )
    rooms = _active_rooms(program)
    if not rooms:
        return []

    preferred_start = session.starts_at.astimezone(zone)
    candidates = []

    for day_offset in range(days_ahead + 1):
        date_value = search_start.date() + timedelta(days=day_offset)
        for starts_at, ends_at in _day_slots(
            organization=organization,
            date_value=date_value,
            duration_minutes=duration_minutes,
            interval_minutes=interval_minutes,
        ):
            if starts_at < search_start:
                continue

            for room in rooms:
                if (
                    not for_makeup
                    and room.id == session.room_id
                    and starts_at == session.starts_at.astimezone(zone)
                    and ends_at == session.ends_at.astimezone(zone)
                ):
                    continue

                conflicts = find_session_conflicts(
                    organization_id=organization.id,
                    room=room,
                    starts_at=starts_at,
                    ends_at=ends_at,
                    instructor_ids=instructor_ids,
                    exclude_session_id=None if for_makeup else session.id,
                    program_id=program.id,
                )
                if conflicts:
                    continue

                candidates.append({
                    "room": {"id": room.id, "title": room.title},
                    "starts_at": starts_at,
                    "ends_at": ends_at,
                    "score": _score_slot(
                        starts_at=starts_at,
                        room_id=room.id,
                        preferred_start=preferred_start,
                        preferred_room_id=session.room_id,
                    ),
                })

        # Avoid scanning the whole horizon after enough good nearby results.
        if len(candidates) >= max_results * 4 and day_offset >= 3:
            break

    candidates.sort(key=lambda item: (item["score"], item["starts_at"], item["room"]["id"]))
    for item in candidates:
        item.pop("score", None)
    return candidates[:max_results]


def suggest_program_schedules(
    *,
    program,
    max_results=6,
    interval_minutes=30,
):
    if program.status != Program.Status.DRAFT:
        raise ValidationError({"status": "پیشنهاد سانس هوشمند برای برنامهٔ پیش‌نویس قابل استفاده است."})

    schedules = list(program.schedules.all().order_by("position", "id"))
    if len(schedules) > 1:
        raise ValidationError({
            "schedules": (
                "پیشنهاد خودکار سانس فعلاً برای برنامه‌های تک‌سانسه قابل استفاده است."
            )
        })

    primary_schedule = schedules[0] if schedules else None
    base_candidates = build_session_candidates(program)
    if not base_candidates:
        return []

    zone = ZoneInfo(program.organization.timezone)
    session_dates = [item["starts_at"].astimezone(zone).date() for item in base_candidates]
    instructor_ids = _program_instructor_ids(program)
    rooms = _active_rooms(program)
    if not rooms or not instructor_ids:
        return []

    preferred_start = (
        primary_schedule.start_time
        if primary_schedule is not None
        else program.start_time
    )
    duration_minutes = (
        primary_schedule.duration_minutes
        if primary_schedule is not None
        else program.duration_minutes
    )
    preferred_minutes = preferred_start.hour * 60 + preferred_start.minute
    possible_times = []
    open_minutes = (
        program.organization.open_time.hour * 60
        + program.organization.open_time.minute
    )
    close_minutes = (
        program.organization.close_time.hour * 60
        + program.organization.close_time.minute
    )
    last_start = close_minutes - duration_minutes
    current = open_minutes
    while current <= last_start:
        possible_times.append(current)
        current += interval_minutes
    possible_times.sort(key=lambda minute: abs(minute - preferred_minutes))

    suggestions = []

    for minute_of_day in possible_times:
        start_hour, start_minute = divmod(minute_of_day, 60)
        for room in rooms:
            generated = []
            valid = True
            for session_date in session_dates:
                starts_at = datetime(
                    session_date.year,
                    session_date.month,
                    session_date.day,
                    start_hour,
                    start_minute,
                    tzinfo=zone,
                )
                ends_at = starts_at + timedelta(minutes=duration_minutes)
                conflicts = find_session_conflicts(
                    organization_id=program.organization_id,
                    room=room,
                    starts_at=starts_at,
                    ends_at=ends_at,
                    instructor_ids=instructor_ids,
                    exclude_session_id=None,
                    program_id=program.id,
                )
                if conflicts:
                    valid = False
                    break
                generated.append({"starts_at": starts_at, "ends_at": ends_at})

            if not valid:
                continue

            suggestions.append({
                "room": {"id": room.id, "title": room.title},
                "start_time": f"{start_hour:02d}:{start_minute:02d}",
                "duration_minutes": duration_minutes,
                "session_count": len(generated),
                "first_starts_at": generated[0]["starts_at"],
                "last_ends_at": generated[-1]["ends_at"],
                "score": (
                    (0 if room.id == program.room_id else 60)
                    + abs(minute_of_day - preferred_minutes)
                ),
            })

            if len(suggestions) >= max_results * 4:
                break
        if len(suggestions) >= max_results * 4:
            break

    suggestions.sort(key=lambda item: (item["score"], item["start_time"], item["room"]["id"]))
    for item in suggestions:
        item.pop("score", None)
    return suggestions[:max_results]
