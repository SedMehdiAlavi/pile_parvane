from django.db.models import Prefetch

from scheduling.models import (
    Session,
    SessionInstructor,
)


def find_candidate_conflicts(
    *,
    program,
    candidates,
    instructor_ids,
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
        .select_related("instructor")
    )

    existing_sessions = list(
        Session.objects
        .filter(
            program__organization_id=(
                program.organization_id
            ),
            starts_at__lt=last_end,
            ends_at__gt=first_start,
        )
        .exclude(status=Session.Status.CANCELLED)
        .select_related("room", "program")
        .prefetch_related(
            Prefetch(
                "instructor_assignments",
                queryset=assignment_queryset,
                to_attr="loaded_instructors",
            )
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

            if existing.room_id == program.room_id:
                conflicts.append({
                    "type": "room",
                    "resource_id": existing.room_id,
                    "resource_name": existing.room.title,
                    "conflicting_session_id": existing.id,
                    "starts_at": existing.starts_at,
                    "ends_at": existing.ends_at,
                })

            for assignment in existing.loaded_instructors:
                if assignment.instructor_id in instructor_ids:
                    conflicts.append({
                        "type": "instructor",
                        "resource_id": (
                            assignment.instructor_id
                        ),
                        "resource_name": (
                            assignment.instructor.full_name
                        ),
                        "conflicting_session_id": existing.id,
                        "starts_at": existing.starts_at,
                        "ends_at": existing.ends_at,
                    })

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
):
    sessions = (
        Session.objects
        .filter(
            program__organization_id=organization_id,
            starts_at__lt=ends_at,
            ends_at__gt=starts_at,
        )
        .exclude(status=Session.Status.CANCELLED)
        .select_related("room", "program")
        .prefetch_related(
            Prefetch(
                "instructor_assignments",
                queryset=(
                    SessionInstructor.objects
                    .select_related("instructor")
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
        if check_room and existing.room_id == room.id:
            conflicts.append({
                "type": "room",
                "resource_id": room.id,
                "resource_name": room.title,
                "conflicting_session_id": existing.id,
                "starts_at": existing.starts_at,
                "ends_at": existing.ends_at,
            })

        for assignment in existing.loaded_instructors:
            if assignment.instructor_id in instructor_ids:
                conflicts.append({
                    "type": "instructor",
                    "resource_id": assignment.instructor_id,
                    "resource_name": (
                        assignment.instructor.full_name
                    ),
                    "conflicting_session_id": existing.id,
                    "starts_at": existing.starts_at,
                    "ends_at": existing.ends_at,
                })

    return conflicts