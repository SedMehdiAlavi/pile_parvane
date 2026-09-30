from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError

from core.jalali import format_jalali_date
from scheduling.models import Program, Session
from scheduling.services.session_generation import build_session_candidates


def _overlaps(left, right):
    return (
        left["starts_at"] < right["ends_at"]
        and left["ends_at"] > right["starts_at"]
    )


def _first_overlap(left_candidates, right_candidates):
    left = sorted(left_candidates, key=lambda item: item["starts_at"])
    right = sorted(right_candidates, key=lambda item: item["starts_at"])
    left_index = 0
    right_index = 0

    while left_index < len(left) and right_index < len(right):
        left_item = left[left_index]
        right_item = right[right_index]

        if _overlaps(left_item, right_item):
            return left_item, right_item

        if left_item["ends_at"] <= right_item["starts_at"]:
            left_index += 1
        else:
            right_index += 1

    return None


def _conflict_payload(*, program, conflicting_program, starts_at, ends_at):
    timezone_info = ZoneInfo(program.organization.timezone)
    local_start = starts_at.astimezone(timezone_info)
    local_end = ends_at.astimezone(timezone_info)

    return {
        "program_id": conflicting_program.id,
        "program_title": conflicting_program.title,
        "starts_at": starts_at,
        "ends_at": ends_at,
        "message": (
            f"مربی در تاریخ {format_jalali_date(local_start)} "
            f"از ساعت {local_start:%H:%M} تا {local_end:%H:%M} "
            f"به برنامه «{conflicting_program.title}» اختصاص دارد."
        ),
    }


def find_instructor_program_conflict(*, program, instructor_id):
    """Return the first exact overlap for an instructor across programs.

    Existing generated sessions are authoritative for activated/paused programs.
    Draft programs do not have sessions yet, so their prospective candidates are
    generated from the program schedules and compared directly.
    """
    if not instructor_id:
        return None

    target_candidates = build_session_candidates(program)
    if not target_candidates:
        return None

    first_start = min(item["starts_at"] for item in target_candidates)
    last_end = max(item["ends_at"] for item in target_candidates)

    existing_sessions = list(
        Session.objects.filter(
            program__organization_id=program.organization_id,
            instructor_assignments__instructor_id=instructor_id,
            starts_at__lt=last_end,
            ends_at__gt=first_start,
        )
        .exclude(program_id=program.pk)
        .exclude(status=Session.Status.CANCELLED)
        .select_related("program")
        .order_by("starts_at", "id")
        .distinct()
    )

    session_candidates = [
        {
            "starts_at": session.starts_at,
            "ends_at": session.ends_at,
            "session": session,
        }
        for session in existing_sessions
    ]
    overlap = _first_overlap(target_candidates, session_candidates)
    if overlap:
        _, existing = overlap
        session = existing["session"]
        return _conflict_payload(
            program=program,
            conflicting_program=session.program,
            starts_at=max(overlap[0]["starts_at"], session.starts_at),
            ends_at=min(overlap[0]["ends_at"], session.ends_at),
        )

    draft_programs = (
        Program.objects.filter(
            organization_id=program.organization_id,
            status=Program.Status.DRAFT,
            instructor_assignments__instructor_id=instructor_id,
        )
        .exclude(pk=program.pk)
        .select_related("organization")
        .prefetch_related("schedules")
        .distinct()
        .order_by("id")
    )

    for other_program in draft_programs:
        try:
            other_candidates = build_session_candidates(other_program)
        except ValidationError:
            # Old/incomplete drafts should not prevent editing a valid program.
            continue

        overlap = _first_overlap(target_candidates, other_candidates)
        if not overlap:
            continue

        target_candidate, other_candidate = overlap
        return _conflict_payload(
            program=program,
            conflicting_program=other_program,
            starts_at=max(
                target_candidate["starts_at"],
                other_candidate["starts_at"],
            ),
            ends_at=min(
                target_candidate["ends_at"],
                other_candidate["ends_at"],
            ),
        )

    return None


def validate_program_instructors_have_no_conflicts(program):
    """Validate all instructors already assigned to a draft program."""
    for assignment in program.instructor_assignments.select_related("instructor"):
        conflict = find_instructor_program_conflict(
            program=program,
            instructor_id=assignment.instructor_id,
        )
        if conflict:
            raise ValidationError({
                "instructors": (
                    f"مربی «{assignment.instructor.full_name}» تداخل زمانی دارد: "
                    f"{conflict['message']}"
                )
            })
