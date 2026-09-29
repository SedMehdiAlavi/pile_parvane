from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from zoneinfo import ZoneInfo

from crm.models import Attendance
from operations.models import Instructor, Room
from scheduling.models import Program, ProgramInstructor, Session, SessionInstructor
from scheduling.services.conflicts import (
    find_candidate_conflicts,
    lock_program_children,
)
from scheduling.services.session_generation import (
    SessionConflictError,
    _build_candidates_from_dates,
    _build_count_dates,
    _create_attendance_for_sessions,
    _create_sessions,
    _validate_assignments,
    build_session_candidates,
)


SESSION_AFFECTING_FIELDS = {
    "room",
    "start_date",
    "weekdays",
    "start_time",
    "duration_minutes",
    "repeat_mode",
    "session_count",
    "schedule_type",
}


@transaction.atomic
def update_active_program(*, program_id, validated_data, actor):
    """
    Update an active program and atomically synchronize its future regular
    sessions. Historical/completed/cancelled/makeup sessions are never
    deleted or rewritten.
    """
    program = (
        Program.objects
        .select_for_update()
        .select_related(
            "organization",
            "service",
            "room",
            "created_by",
        )
        .get(pk=program_id)
    )

    if program.status != Program.Status.ACTIVE:
        raise ValidationError({
            "status": "این عملیات فقط برای برنامهٔ فعال مجاز است."
        })

    validated_data = dict(validated_data)

    if (
        "schedule_type" in validated_data
        and validated_data["schedule_type"] != program.schedule_type
    ):
        raise ValidationError({
            "schedule_type": (
                "نحوه برگزاری برنامهٔ فعال قابل تغییر نیست؛ "
                "برای تغییر بین تک‌جلسه‌ای و تکرارشونده برنامهٔ جدید بسازید."
            )
        })

    if (
        "service" in validated_data
        and validated_data["service"].id != program.service_id
    ):
        raise ValidationError({
            "service_id": (
                "خدمت برنامهٔ فعال قابل تغییر نیست؛ "
                "برای خدمت دیگر یک برنامهٔ جدید بسازید."
            )
        })

    # The UI intentionally submits no session_count for month-based programs.
    # For an already-active MONTH program, session_count stores the realized
    # number of regular sessions, so a null form value must not turn a
    # metadata-only edit into a schedule rewrite (or erase that count).
    target_repeat_mode = validated_data.get("repeat_mode", program.repeat_mode)
    if (
        target_repeat_mode == Program.RepeatMode.MONTH
        and validated_data.get("session_count") is None
    ):
        validated_data.pop("session_count", None)

    changed_session_fields = {
        field
        for field in SESSION_AFFECTING_FIELDS
        if field in validated_data
        and getattr(program, field) != validated_data[field]
    }

    for field, value in validated_data.items():
        setattr(program, field, value)

    if not program.organization.is_active:
        raise ValidationError({"organization": "مجموعه غیرفعال است."})
    if not program.service.is_active:
        raise ValidationError({"service_id": "خدمت برنامه غیرفعال است."})
    if not program.room.is_active:
        raise ValidationError({"room_id": "اتاق برنامه غیرفعال است."})

    # Metadata-only edits (title/capacity/session name) do not need to
    # touch session rows.
    if not changed_session_fields:
        program.full_clean()
        program.save()
        return {
            "program": program,
            "updated_session_count": 0,
            "created_session_count": 0,
            "cancelled_session_count": 0,
        }

    # For the current repeat modes end_date is derived from synchronized
    # sessions. Legacy programs still need their explicit end_date to build
    # candidate dates, so it is preserved there.
    if program.repeat_mode:
        program.end_date = None
    program.full_clean()

    assignments = list(
        ProgramInstructor.objects
        .select_for_update()
        .filter(program=program)
        .select_related("instructor")
        .order_by("instructor_id")
    )
    _validate_assignments(program=program, assignments=assignments)

    instructor_ids = [assignment.instructor_id for assignment in assignments]

    Room.objects.select_for_update().get(pk=program.room_id)
    list(
        Instructor.objects
        .select_for_update()
        .filter(id__in=instructor_ids)
        .order_by("id")
    )

    lock_program_children(program.id)

    cutoff = timezone.now()

    mutable_sessions = list(
        Session.objects
        .select_for_update()
        .filter(
            program=program,
            session_type=Session.SessionType.REGULAR,
            status=Session.Status.SCHEDULED,
            starts_at__gte=cutoff,
        )
        .order_by("starts_at", "id")
    )
    mutable_session_ids = [session.id for session in mutable_sessions]

    immutable_non_cancelled_count = (
        Session.objects
        .filter(
            program=program,
            session_type=Session.SessionType.REGULAR,
        )
        .exclude(status=Session.Status.CANCELLED)
        .exclude(id__in=mutable_session_ids)
        .count()
    )

    if (
        program.repeat_mode in {Program.RepeatMode.COUNT, Program.RepeatMode.OPEN}
        and program.session_count is not None
        and program.session_count < immutable_non_cancelled_count
    ):
        raise ValidationError({
            "session_count": (
                "تعداد جلسات نمی‌تواند از تعداد جلسات تاریخی برنامه کمتر باشد."
            )
        })

    if program.repeat_mode in {Program.RepeatMode.COUNT, Program.RepeatMode.OPEN}:
        desired_total = program.session_count or 0
        future_needed = desired_total - immutable_non_cancelled_count

        if future_needed:
            zone = ZoneInfo(program.organization.timezone)
            local_today = cutoff.astimezone(zone).date()
            candidate_start_date = max(program.start_date, local_today)

            # At most one generated occurrence can already have passed today.
            # Generate one spare date, then keep exactly the remaining target.
            session_dates = _build_count_dates(
                program=program,
                count=future_needed + 1,
                start_date=candidate_start_date,
            )
            generated = _build_candidates_from_dates(
                program=program,
                session_dates=session_dates,
            )
            candidates = [
                candidate
                for candidate in generated
                if candidate["starts_at"] >= cutoff
            ][:future_needed]

            if len(candidates) != future_needed:
                raise ValidationError({
                    "session_count": (
                        "امکان ساخت تعداد جلسات آیندهٔ موردنیاز با این الگو وجود ندارد."
                    )
                })
        else:
            candidates = []
    else:
        all_candidates = build_session_candidates(program)
        candidates = [
            candidate
            for candidate in all_candidates
            if candidate["starts_at"] >= cutoff
        ]

    conflict_sets = find_candidate_conflicts(
        program=program,
        candidates=candidates,
        instructor_ids=set(instructor_ids),
        exclude_session_ids=mutable_session_ids,
    )

    preview_sessions = []
    for candidate, conflicts in zip(candidates, conflict_sets, strict=True):
        preview_sessions.append({
            "starts_at": candidate["starts_at"],
            "ends_at": candidate["ends_at"],
            "has_conflict": bool(conflicts),
            "conflicts": conflicts,
        })

    preview = {
        "session_count": len(preview_sessions),
        "conflict_count": sum(bool(item["conflicts"]) for item in preview_sessions),
        "has_conflicts": any(item["conflicts"] for item in preview_sessions),
        "sessions": preview_sessions,
    }

    if preview["has_conflicts"]:
        raise SessionConflictError(preview)

    # Save the new program pattern before writing its synchronized sessions.
    program.save()

    pair_count = min(len(mutable_sessions), len(preview_sessions))
    updated_sessions = []

    for index in range(pair_count):
        session = mutable_sessions[index]
        candidate = preview_sessions[index]

        session.room = program.room
        session.starts_at = candidate["starts_at"]
        session.ends_at = candidate["ends_at"]
        session.is_conflict_overridden = False
        session.override_by = None
        session.override_reason = ""
        session.overridden_at = None
        session.full_clean()
        session.save()

        # Whole-pattern edit means future session instructors return to the
        # current program-level assignments as one atomic unit.
        SessionInstructor.objects.filter(session=session).delete()
        SessionInstructor.objects.bulk_create([
            SessionInstructor(
                session=session,
                instructor=assignment.instructor,
                role=assignment.role,
                assigned_by=actor,
                notes=assignment.notes,
            )
            for assignment in assignments
        ])
        updated_sessions.append(session)

    remaining_preview = {
        **preview,
        "sessions": preview_sessions[pair_count:],
    }
    remaining_preview["session_count"] = len(remaining_preview["sessions"])
    remaining_preview["conflict_count"] = 0
    remaining_preview["has_conflicts"] = False

    created_sessions = _create_sessions(
        program=program,
        assignments=assignments,
        preview=remaining_preview,
        actor=actor,
        allow_override=False,
        override_reason="",
    ) if remaining_preview["sessions"] else []

    _create_attendance_for_sessions(
        program=program,
        sessions=created_sessions,
    )

    cancelled_sessions = mutable_sessions[pair_count:]
    cancelled_at = timezone.now()

    for session in cancelled_sessions:
        session.status = Session.Status.CANCELLED
        session.cancelled_at = cancelled_at
        session.cancelled_by = actor
        session.cancellation_reason = "لغو خودکار در ویرایش یکپارچهٔ برنامه فعال"
        session.full_clean()
        session.save()

        Attendance.objects.filter(
            session=session,
            status=Attendance.Status.UNMARKED,
        ).update(status=Attendance.Status.CANCELLED)

    regular_sessions = (
        Session.objects
        .filter(
            program=program,
            session_type=Session.SessionType.REGULAR,
        )
        .exclude(status=Session.Status.CANCELLED)
        .order_by("-starts_at")
    )

    last_session = regular_sessions.first()
    actual_session_count = regular_sessions.count()

    if last_session is not None:
        zone = ZoneInfo(program.organization.timezone)
        program.end_date = last_session.starts_at.astimezone(zone).date()
    else:
        program.end_date = None

    if program.repeat_mode:
        program.session_count = actual_session_count

    program.save(update_fields=["end_date", "session_count", "updated_at"])

    result = {
        "program": program,
        "updated_session_count": len(updated_sessions),
        "created_session_count": len(created_sessions),
        "cancelled_session_count": len(cancelled_sessions),
    }

    from messaging.services.notifications import notify_program_schedule_updated
    notify_program_schedule_updated(program=program, result=result)

    return result
