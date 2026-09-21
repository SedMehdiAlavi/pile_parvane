from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.db.models import Prefetch

from core.jalali import jalali_month_start, same_jalali_month

from organizations.models import Organization
from scheduling.models import (
    InstructorUnavailability,
    Session,
    SessionInstructor,
)

from scheduling.services.calendar_rules import (
    find_calendar_conflicts,
    load_calendar_overrides,
)


def _availability_applies_on_date(
    availability,
    target_date,
):
    if (
        availability.repeat_mode
        == InstructorUnavailability.RepeatMode.ONCE
    ):
        return availability.date == target_date

    return (
        target_date >= availability.date
        and same_jalali_month(
            target_date,
            availability.date,
        )
        and target_date.weekday()
        == availability.date.weekday()
    )


def _date_range(
    start_date,
    end_date,
):
    current = start_date

    while current <= end_date:
        yield current
        current += timedelta(days=1)


def _load_unavailability(
    *,
    organization_id,
    instructor_ids,
    starts_at,
    ends_at,
    timezone_name,
):
    if not instructor_ids:
        return []

    zone = ZoneInfo(
        timezone_name
    )

    local_start = starts_at.astimezone(
        zone
    )

    local_end = ends_at.astimezone(
        zone
    )

    first_date = jalali_month_start(
        local_start.date()
    )

    last_date = local_end.date()

    return list(
        InstructorUnavailability.objects
        .filter(
            organization_id=organization_id,
            instructor_id__in=instructor_ids,
            date__gte=first_date,
            date__lte=last_date,
        )
        .select_related(
            "instructor"
        )
    )


def _find_unavailability_conflicts(
    *,
    blocks,
    starts_at,
    ends_at,
    timezone_name,
):
    zone = ZoneInfo(
        timezone_name
    )

    local_start = starts_at.astimezone(
        zone
    )

    local_end = ends_at.astimezone(
        zone
    )

    conflicts = []

    for target_date in _date_range(
        local_start.date(),
        local_end.date(),
    ):
        for block in blocks:
            if not _availability_applies_on_date(
                block,
                target_date,
            ):
                continue

            block_start = datetime.combine(
                target_date,
                block.start_time,
                tzinfo=zone,
            )

            block_end = datetime.combine(
                target_date,
                block.end_time,
                tzinfo=zone,
            )

            overlaps = (
                starts_at < block_end
                and ends_at > block_start
            )

            if not overlaps:
                continue

            conflicts.append({
                "type": "instructor",
                "source": "unavailability",
                "resource_id": (
                    block.instructor_id
                ),
                "resource_name": (
                    block.instructor.full_name
                ),
                "conflicting_session_id": None,
                "unavailability_id": block.id,
                "starts_at": block_start,
                "ends_at": block_end,
                "note": block.note,
            })

    return conflicts


def find_candidate_conflicts(
    *,
    program,
    candidates,
    instructor_ids,
    exclude_session_ids=None,
):
    if not candidates:
        return []

    first_start = min(
        candidate["starts_at"]
        for candidate in candidates
    )

    last_end = max(
        candidate["ends_at"]
        for candidate in candidates
    )

    assignment_queryset = (
        SessionInstructor.objects
        .select_related(
            "instructor"
        )
    )

    existing_sessions_queryset = (
        Session.objects
        .filter(
            program__organization_id=(
                program.organization_id
            ),
            starts_at__lt=last_end,
            ends_at__gt=first_start,
        )
        .exclude(
            status=Session.Status.CANCELLED
        )
    )

    if exclude_session_ids:
        existing_sessions_queryset = (
            existing_sessions_queryset.exclude(
                id__in=exclude_session_ids
            )
        )

    existing_sessions = list(
        existing_sessions_queryset
        .select_related(
            "room",
            "program",
        )
        .prefetch_related(
            Prefetch(
                "instructor_assignments",
                queryset=assignment_queryset,
                to_attr="loaded_instructors",
            )
        )
    )


    unavailability_blocks = (
        _load_unavailability(
            organization_id=(
                program.organization_id
            ),
            instructor_ids=instructor_ids,
            starts_at=first_start,
            ends_at=last_end,
            timezone_name=(
                program.organization.timezone
            ),
        )
    )


    calendar_overrides = (
        load_calendar_overrides(
            organization=program.organization,
            starts_at=first_start,
            ends_at=last_end,
        )
    )


    results = []


    for candidate in candidates:

        conflicts = []


        for existing in existing_sessions:

            overlaps = (
                existing.starts_at
                < candidate["ends_at"]
                and existing.ends_at
                > candidate["starts_at"]
            )


            if not overlaps:
                continue


            if (
                existing.room_id
                == program.room_id
            ):
                conflicts.append({
                    "type": "room",
                    "source": "session",
                    "resource_id":
                        existing.room_id,
                    "resource_name":
                        existing.room.title,
                    "conflicting_session_id":
                        existing.id,
                    "starts_at":
                        existing.starts_at,
                    "ends_at":
                        existing.ends_at,
                })


            for assignment in (
                existing.loaded_instructors
            ):
                if (
                    assignment.instructor_id
                    in instructor_ids
                ):
                    conflicts.append({
                        "type": "instructor",
                        "source": "session",
                        "resource_id":
                            assignment.instructor_id,
                        "resource_name":
                            (
                                assignment
                                .instructor
                                .full_name
                            ),
                        "conflicting_session_id":
                            existing.id,
                        "starts_at":
                            existing.starts_at,
                        "ends_at":
                            existing.ends_at,
                    })


        conflicts.extend(
            _find_unavailability_conflicts(
                blocks=unavailability_blocks,
                starts_at=(
                    candidate["starts_at"]
                ),
                ends_at=(
                    candidate["ends_at"]
                ),
                timezone_name=(
                    program.organization.timezone
                ),
            )
        )


        conflicts.extend(
            find_calendar_conflicts(
                organization=(
                    program.organization
                ),
                starts_at=(
                    candidate["starts_at"]
                ),
                ends_at=(
                    candidate["ends_at"]
                ),
                overrides=(
                    calendar_overrides
                ),
            )
        )


        results.append(
            conflicts
        )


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
):
    organization = (
        Organization.objects
        .only(
            "id",
            "name",
            "timezone",
            "open_time",
            "close_time",
            "closed_weekdays",
        )
        .get(
            pk=organization_id
        )
    )


    sessions = (
        Session.objects
        .filter(
            program__organization_id=(
                organization_id
            ),
            starts_at__lt=ends_at,
            ends_at__gt=starts_at,
        )
        .exclude(
            status=Session.Status.CANCELLED
        )
        .select_related(
            "room",
            "program",
        )
        .prefetch_related(
            Prefetch(
                "instructor_assignments",
                queryset=(
                    SessionInstructor.objects
                    .select_related(
                        "instructor"
                    )
                ),
                to_attr="loaded_instructors",
            )
        )
    )


    if exclude_session_id is not None:
        sessions = sessions.exclude(
            pk=exclude_session_id
        )


    conflicts = []


    for existing in sessions:

        if (
            check_room
            and existing.room_id
            == room.id
        ):
            conflicts.append({
                "type": "room",
                "source": "session",
                "resource_id": room.id,
                "resource_name": (
                    room.title
                ),
                "conflicting_session_id":
                    existing.id,
                "starts_at":
                    existing.starts_at,
                "ends_at":
                    existing.ends_at,
            })


        for assignment in (
            existing.loaded_instructors
        ):

            if (
                assignment.instructor_id
                in instructor_ids
            ):
                conflicts.append({
                    "type": "instructor",
                    "source": "session",
                    "resource_id": (
                        assignment
                        .instructor_id
                    ),
                    "resource_name": (
                        assignment
                        .instructor
                        .full_name
                    ),
                    "conflicting_session_id":
                        existing.id,
                    "starts_at":
                        existing.starts_at,
                    "ends_at":
                        existing.ends_at,
                })


    blocks = _load_unavailability(
        organization_id=(
            organization_id
        ),
        instructor_ids=(
            instructor_ids
        ),
        starts_at=starts_at,
        ends_at=ends_at,
        timezone_name=(
            organization.timezone
        ),
    )


    conflicts.extend(
        _find_unavailability_conflicts(
            blocks=blocks,
            starts_at=starts_at,
            ends_at=ends_at,
            timezone_name=(
                organization.timezone
            ),
        )
    )


    conflicts.extend(
        find_calendar_conflicts(
            organization=organization,
            starts_at=starts_at,
            ends_at=ends_at,
        )
    )


    return conflicts