from collections import defaultdict
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Prefetch, Q

from core.jalali import same_jalali_month, same_jalali_year
from organizations.models import Organization
from scheduling.models import (
    Disruption,
    InstructorUnavailability,
    Session,
    SessionInstructor,
)
from scheduling.services.calendar_rules import (
    find_calendar_conflicts,
    load_calendar_overrides,
    load_official_holidays,
)


def _availability_applies_on_date(availability, target_date):
    if availability.repeat_mode == InstructorUnavailability.RepeatMode.ONCE:
        return availability.date == target_date

    if target_date < availability.date:
        return False

    weekday = (
        availability.weekday
        if availability.weekday is not None
        else availability.date.weekday()
    )

    if target_date.weekday() != weekday:
        return False

    if availability.repeat_mode == InstructorUnavailability.RepeatMode.WEEKLY:
        return same_jalali_month(target_date, availability.date)

    if availability.repeat_mode == InstructorUnavailability.RepeatMode.WEEKLY_YEAR:
        return same_jalali_year(target_date, availability.date)

    return False


def _date_range(start_date, end_date):
    current = start_date
    while current <= end_date:
        yield current
        current += timedelta(days=1)


def _load_unavailability(
    *, organization_id, instructor_ids, starts_at, ends_at, timezone_name
):
    if not instructor_ids:
        return []

    zone = ZoneInfo(timezone_name)
    local_start = starts_at.astimezone(zone)
    local_end = ends_at.astimezone(zone)
    first_date = local_start.date()
    last_date = local_end.date()

    return list(
        InstructorUnavailability.objects.filter(
            organization_id=organization_id,
            instructor_id__in=instructor_ids,
            date__lte=last_date,
        ).filter(
            Q(
                repeat_mode=InstructorUnavailability.RepeatMode.ONCE,
                date__gte=first_date,
            )
            | Q(
                repeat_mode__in=[
                    InstructorUnavailability.RepeatMode.WEEKLY,
                    InstructorUnavailability.RepeatMode.WEEKLY_YEAR,
                ]
            )
        ).select_related("instructor")
    )


def _find_unavailability_conflicts(
    *, blocks, starts_at, ends_at, timezone_name
):
    zone = ZoneInfo(timezone_name)
    local_start = starts_at.astimezone(zone)
    local_end = ends_at.astimezone(zone)
    conflicts = []

    for target_date in _date_range(local_start.date(), local_end.date()):
        for block in blocks:
            if not _availability_applies_on_date(block, target_date):
                continue

            block_start = datetime.combine(
                target_date, block.start_time, tzinfo=zone
            )
            block_end = datetime.combine(
                target_date, block.end_time, tzinfo=zone
            )

            if starts_at < block_end and ends_at > block_start:
                conflicts.append({
                    "type": "instructor",
                    "source": "unavailability",
                    "resource_id": block.instructor_id,
                    "resource_name": block.instructor.full_name,
                    "conflicting_session_id": None,
                    "unavailability_id": block.id,
                    "starts_at": block_start,
                    "ends_at": block_end,
                    "note": block.note,
                    "overridable": True,
                })

    return conflicts


def _load_active_disruptions(*, organization_id, starts_at, ends_at):
    return list(
        Disruption.objects.filter(
            organization_id=organization_id,
            status=Disruption.Status.ACTIVE,
            starts_at__lt=ends_at,
            ends_at__gt=starts_at,
        )
        .prefetch_related(
            "rooms",
            "instructors",
            Prefetch(
                "affected_sessions",
                queryset=Session.objects.prefetch_related(
                    "instructor_assignments"
                ),
                to_attr="loaded_affected_sessions",
            ),
        )
    )


def _disruption_conflicts_for_slot(
    *, disruptions, room_id, instructor_ids, starts_at, ends_at
):
    instructor_ids = set(instructor_ids or [])
    conflicts = []

    for disruption in disruptions:
        if not (
            disruption.starts_at < ends_at
            and disruption.ends_at > starts_at
        ):
            continue

        blocked_rooms = {room.id for room in disruption.rooms.all()}
        blocked_instructors = {
            instructor.id for instructor in disruption.instructors.all()
        }

        # Session-scoped disruptions do not necessarily carry explicit M2M
        # resources. Only in that scope, derive the blocked resources from
        # the cancelled affected session. Time-range disruptions must block
        # exactly the rooms/instructors selected by the user.
        if disruption.scope == Disruption.Scope.SESSION:
            for affected in getattr(
                disruption, "loaded_affected_sessions", []
            ):
                blocked_rooms.add(affected.room_id)
                blocked_instructors.update(
                    assignment.instructor_id
                    for assignment in affected.instructor_assignments.all()
                )

        if disruption.affects_all:
            conflicts.append({
                "type": "organization",
                "source": "disruption",
                "resource_id": disruption.organization_id,
                "resource_name": "تمام منابع مجموعه",
                "disruption_id": disruption.id,
                "starts_at": disruption.starts_at,
                "ends_at": disruption.ends_at,
                "note": disruption.reason,
                "overridable": False,
            })
            continue

        if room_id in blocked_rooms:
            conflicts.append({
                "type": "room",
                "source": "disruption",
                "resource_id": room_id,
                "resource_name": None,
                "disruption_id": disruption.id,
                "starts_at": disruption.starts_at,
                "ends_at": disruption.ends_at,
                "note": disruption.reason,
                "overridable": False,
            })

        for instructor_id in sorted(
            instructor_ids.intersection(blocked_instructors)
        ):
            conflicts.append({
                "type": "instructor",
                "source": "disruption",
                "resource_id": instructor_id,
                "resource_name": None,
                "disruption_id": disruption.id,
                "starts_at": disruption.starts_at,
                "ends_at": disruption.ends_at,
                "note": disruption.reason,
                "overridable": False,
            })

    return conflicts


def _confirmed_children_by_program(program_ids):
    if not program_ids:
        return {}

    # Local import avoids making scheduling model import order depend on CRM.
    from crm.models import Registration

    mapping = defaultdict(dict)
    rows = (
        Registration.objects.filter(
            program_id__in=program_ids,
            status=Registration.Status.CONFIRMED,
        )
        .select_related("child")
        .values("program_id", "child_id", "child__name")
    )
    for row in rows:
        mapping[row["program_id"]][row["child_id"]] = row["child__name"]
    return mapping


def _child_conflicts(
    *, target_program_id, existing_sessions, starts_at, ends_at
):
    if not target_program_id:
        return []

    program_ids = {target_program_id}
    program_ids.update(session.program_id for session in existing_sessions)
    children_by_program = _confirmed_children_by_program(program_ids)
    target_children = children_by_program.get(target_program_id, {})

    if not target_children:
        return []

    conflicts = []
    seen = set()

    for existing in existing_sessions:
        if not (
            existing.starts_at < ends_at
            and existing.ends_at > starts_at
        ):
            continue

        common_children = set(target_children).intersection(
            children_by_program.get(existing.program_id, {})
        )
        for child_id in common_children:
            key = (child_id, existing.id)
            if key in seen:
                continue
            seen.add(key)
            conflicts.append({
                "type": "child",
                "source": "registration",
                "resource_id": child_id,
                "resource_name": target_children[child_id],
                "conflicting_session_id": existing.id,
                "conflicting_program_id": existing.program_id,
                "starts_at": existing.starts_at,
                "ends_at": existing.ends_at,
                "overridable": False,
            })

    return conflicts


def has_hard_conflicts(conflicts):
    return any(conflict.get("overridable") is False for conflict in conflicts)


def find_candidate_conflicts(
    *, program, candidates, instructor_ids, exclude_session_ids=None
):
    if not candidates:
        return []

    first_start = min(candidate["starts_at"] for candidate in candidates)
    last_end = max(candidate["ends_at"] for candidate in candidates)

    assignment_queryset = SessionInstructor.objects.select_related(
        "instructor"
    )
    existing_sessions_queryset = (
        Session.objects.filter(
            program__organization_id=program.organization_id,
            starts_at__lt=last_end,
            ends_at__gt=first_start,
        )
        .exclude(status=Session.Status.CANCELLED)
    )

    if exclude_session_ids:
        existing_sessions_queryset = existing_sessions_queryset.exclude(
            id__in=exclude_session_ids
        )

    existing_sessions = list(
        existing_sessions_queryset.select_related("room", "program").prefetch_related(
            Prefetch(
                "instructor_assignments",
                queryset=assignment_queryset,
                to_attr="loaded_instructors",
            )
        )
    )

    unavailability_blocks = _load_unavailability(
        organization_id=program.organization_id,
        instructor_ids=instructor_ids,
        starts_at=first_start,
        ends_at=last_end,
        timezone_name=program.organization.timezone,
    )
    calendar_overrides = load_calendar_overrides(
        organization=program.organization,
        starts_at=first_start,
        ends_at=last_end,
    )
    official_holidays = load_official_holidays(
        starts_at=first_start,
        ends_at=last_end,
        timezone_name=program.organization.timezone,
    )
    disruptions = _load_active_disruptions(
        organization_id=program.organization_id,
        starts_at=first_start,
        ends_at=last_end,
    )

    results = []
    for candidate in candidates:
        conflicts = []
        overlapping_sessions = []

        for existing in existing_sessions:
            overlaps = (
                existing.starts_at < candidate["ends_at"]
                and existing.ends_at > candidate["starts_at"]
            )
            if not overlaps:
                continue

            overlapping_sessions.append(existing)

            if existing.room_id == program.room_id:
                conflicts.append({
                    "type": "room",
                    "source": "session",
                    "resource_id": existing.room_id,
                    "resource_name": existing.room.title,
                    "conflicting_session_id": existing.id,
                    "starts_at": existing.starts_at,
                    "ends_at": existing.ends_at,
                    "overridable": True,
                })

            for assignment in existing.loaded_instructors:
                if assignment.instructor_id in instructor_ids:
                    conflicts.append({
                        "type": "instructor",
                        "source": "session",
                        "resource_id": assignment.instructor_id,
                        "resource_name": assignment.instructor.full_name,
                        "conflicting_session_id": existing.id,
                        "starts_at": existing.starts_at,
                        "ends_at": existing.ends_at,
                        "overridable": True,
                    })

        conflicts.extend(
            _child_conflicts(
                target_program_id=program.id,
                existing_sessions=overlapping_sessions,
                starts_at=candidate["starts_at"],
                ends_at=candidate["ends_at"],
            )
        )
        conflicts.extend(
            _find_unavailability_conflicts(
                blocks=unavailability_blocks,
                starts_at=candidate["starts_at"],
                ends_at=candidate["ends_at"],
                timezone_name=program.organization.timezone,
            )
        )
        conflicts.extend(
            find_calendar_conflicts(
                organization=program.organization,
                starts_at=candidate["starts_at"],
                ends_at=candidate["ends_at"],
                overrides=calendar_overrides,
                official_holidays=official_holidays,
            )
        )
        for conflict in conflicts:
            conflict.setdefault("overridable", True)

        conflicts.extend(
            _disruption_conflicts_for_slot(
                disruptions=disruptions,
                room_id=program.room_id,
                instructor_ids=instructor_ids,
                starts_at=candidate["starts_at"],
                ends_at=candidate["ends_at"],
            )
        )
        results.append(conflicts)

    return results


def find_session_conflicts(
    *,
    organization_id,
    room,
    starts_at,
    ends_at,
    instructor_ids,
    exclude_session_id=None,
    check_room=True,
    program_id=None,
):
    organization = (
        Organization.objects.only(
            "id", "name", "timezone", "open_time", "close_time", "closed_weekdays"
        ).get(pk=organization_id)
    )

    sessions = (
        Session.objects.filter(
            program__organization_id=organization_id,
            starts_at__lt=ends_at,
            ends_at__gt=starts_at,
        )
        .exclude(status=Session.Status.CANCELLED)
        .select_related("room", "program")
        .prefetch_related(
            Prefetch(
                "instructor_assignments",
                queryset=SessionInstructor.objects.select_related("instructor"),
                to_attr="loaded_instructors",
            )
        )
    )
    if exclude_session_id is not None:
        sessions = sessions.exclude(pk=exclude_session_id)

    existing_sessions = list(sessions)
    conflicts = []

    for existing in existing_sessions:
        if check_room and existing.room_id == room.id:
            conflicts.append({
                "type": "room",
                "source": "session",
                "resource_id": room.id,
                "resource_name": room.title,
                "conflicting_session_id": existing.id,
                "starts_at": existing.starts_at,
                "ends_at": existing.ends_at,
                "overridable": True,
            })

        for assignment in existing.loaded_instructors:
            if assignment.instructor_id in instructor_ids:
                conflicts.append({
                    "type": "instructor",
                    "source": "session",
                    "resource_id": assignment.instructor_id,
                    "resource_name": assignment.instructor.full_name,
                    "conflicting_session_id": existing.id,
                    "starts_at": existing.starts_at,
                    "ends_at": existing.ends_at,
                    "overridable": True,
                })

    conflicts.extend(
        _child_conflicts(
            target_program_id=program_id,
            existing_sessions=existing_sessions,
            starts_at=starts_at,
            ends_at=ends_at,
        )
    )

    blocks = _load_unavailability(
        organization_id=organization_id,
        instructor_ids=instructor_ids,
        starts_at=starts_at,
        ends_at=ends_at,
        timezone_name=organization.timezone,
    )
    conflicts.extend(
        _find_unavailability_conflicts(
            blocks=blocks,
            starts_at=starts_at,
            ends_at=ends_at,
            timezone_name=organization.timezone,
        )
    )

    overrides = load_calendar_overrides(
        organization=organization,
        starts_at=starts_at,
        ends_at=ends_at,
    )
    official_holidays = load_official_holidays(
        starts_at=starts_at,
        ends_at=ends_at,
        timezone_name=organization.timezone,
    )
    calendar_conflicts = find_calendar_conflicts(
        organization=organization,
        starts_at=starts_at,
        ends_at=ends_at,
        overrides=overrides,
        official_holidays=official_holidays,
    )
    for conflict in calendar_conflicts:
        conflict.setdefault("overridable", True)
    conflicts.extend(calendar_conflicts)

    disruptions = _load_active_disruptions(
        organization_id=organization_id,
        starts_at=starts_at,
        ends_at=ends_at,
    )
    conflicts.extend(
        _disruption_conflicts_for_slot(
            disruptions=disruptions,
            room_id=room.id if check_room else None,
            instructor_ids=instructor_ids,
            starts_at=starts_at,
            ends_at=ends_at,
        )
    )

    return conflicts


def find_child_registration_conflicts(*, child_id, program, exclude_registration_id=None):
    """Return overlaps between a target program and a child's other confirmed programs."""
    from crm.models import Registration

    target_sessions = list(
        Session.objects.filter(program=program)
        .exclude(status=Session.Status.CANCELLED)
        .order_by("starts_at")
    )
    if not target_sessions:
        return []

    registrations = Registration.objects.filter(
        child_id=child_id,
        status=Registration.Status.CONFIRMED,
        organization_id=program.organization_id,
        program__isnull=False,
    ).exclude(program=program)
    if exclude_registration_id is not None:
        registrations = registrations.exclude(pk=exclude_registration_id)

    other_program_ids = list(registrations.values_list("program_id", flat=True))
    if not other_program_ids:
        return []

    first_start = min(session.starts_at for session in target_sessions)
    last_end = max(session.ends_at for session in target_sessions)
    other_sessions = list(
        Session.objects.filter(
            program_id__in=other_program_ids,
            starts_at__lt=last_end,
            ends_at__gt=first_start,
        )
        .exclude(status=Session.Status.CANCELLED)
        .select_related("program")
        .order_by("starts_at")
    )

    conflicts = []
    for target in target_sessions:
        for existing in other_sessions:
            if target.starts_at < existing.ends_at and target.ends_at > existing.starts_at:
                conflicts.append({
                    "type": "child",
                    "source": "registration",
                    "resource_id": child_id,
                    "conflicting_session_id": existing.id,
                    "conflicting_program_id": existing.program_id,
                    "target_session_id": target.id,
                    "starts_at": existing.starts_at,
                    "ends_at": existing.ends_at,
                    "overridable": False,
                })
    return conflicts


def lock_program_children(program_id):
    """Lock confirmed children for a program inside the caller's transaction."""
    from crm.models import Child, Registration

    child_ids = list(
        Registration.objects.filter(
            program_id=program_id,
            status=Registration.Status.CONFIRMED,
        )
        .order_by("child_id")
        .values_list("child_id", flat=True)
        .distinct()
    )
    if child_ids:
        list(
            Child.objects.select_for_update()
            .filter(id__in=child_ids)
            .order_by("id")
        )
    return child_ids
