from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)
from django.db import transaction
from django.utils import timezone

from operations.models import (
    Instructor,
    OrganizationInstructor,
    Room,
)
from scheduling.models import (
    Program,
    ProgramInstructor,
    Session,
    SessionInstructor,
)
from scheduling.services.conflicts import (
    find_candidate_conflicts,
)


class SessionConflictError(Exception):
    def __init__(self, preview):
        self.preview = preview
        super().__init__("Session conflicts detected.")


def validate_program_for_generation(
    program,
    assignments,
):
    errors = {}

    if program.status != Program.Status.DRAFT:
        errors["status"] = (
            "فقط برنامهٔ پیش‌نویس قابل فعال‌سازی است."
        )

    if not program.organization.is_active:
        errors["organization"] = "مجموعه غیرفعال است."

    if not program.service.is_active:
        errors["service"] = "خدمت برنامه غیرفعال است."

    if not program.room.is_active:
        errors["room"] = "اتاق برنامه غیرفعال است."

    if (
        program.program_type
        == Program.ProgramType.RECURRING
        and not program.end_date
    ):
        errors["end_date"] = (
            "برای برنامهٔ تکرارشونده تاریخ پایان الزامی است."
        )

    if not assignments:
        errors["instructors"] = (
            "برنامه باید حداقل یک مربی داشته باشد."
        )

    primary_count = sum(
        assignment.role
        == ProgramInstructor.Role.PRIMARY
        for assignment in assignments
    )

    if primary_count != 1:
        errors["instructors"] = (
            "برنامه باید دقیقاً یک مربی اصلی داشته باشد."
        )

    for assignment in assignments:
        instructor = assignment.instructor

        if not instructor.is_active:
            errors["instructors"] = (
                f"مربی «{instructor.full_name}» غیرفعال است."
            )
            break

        has_membership = (
            OrganizationInstructor.objects.filter(
                organization_id=program.organization_id,
                instructor_id=instructor.id,
                is_active=True,
            ).exists()
        )

        if not has_membership:
            errors["instructors"] = (
                f"همکاری مربی «{instructor.full_name}» "
                "با مجموعه غیرفعال است."
            )
            break

    if errors:
        raise ValidationError(errors)


def build_session_candidates(program):
    timezone_info = ZoneInfo(
        program.organization.timezone
    )

    if (
        program.program_type
        == Program.ProgramType.ONE_TIME
    ):
        session_dates = [program.start_date]

    else:
        session_dates = []
        current_date = program.start_date

        while current_date <= program.end_date:
            if current_date.weekday() in program.weekdays:
                session_dates.append(current_date)

            current_date += timedelta(days=1)

    candidates = []

    for session_date in session_dates:
        starts_at = datetime.combine(
            session_date,
            program.start_time,
            tzinfo=timezone_info,
        )

        ends_at = starts_at + timedelta(
            minutes=program.duration_minutes,
        )

        candidates.append({
            "starts_at": starts_at,
            "ends_at": ends_at,
        })

    if not candidates:
        raise ValidationError({
            "weekdays": (
                "با روزهای انتخاب‌شده هیچ جلسه‌ای "
                "در بازهٔ برنامه تولید نمی‌شود."
            )
        })

    return candidates


def build_program_preview(
    program,
    assignments,
):
    validate_program_for_generation(
        program,
        assignments,
    )

    candidates = build_session_candidates(program)

    instructor_ids = {
        assignment.instructor_id
        for assignment in assignments
    }

    conflicts = find_candidate_conflicts(
        program=program,
        candidates=candidates,
        instructor_ids=instructor_ids,
    )

    sessions = []

    for candidate, session_conflicts in zip(
        candidates,
        conflicts,
        strict=True,
    ):
        sessions.append({
            "starts_at": candidate["starts_at"],
            "ends_at": candidate["ends_at"],
            "has_conflict": bool(session_conflicts),
            "conflicts": session_conflicts,
        })

    return {
        "session_count": len(sessions),
        "conflict_count": sum(
            bool(item["conflicts"])
            for item in sessions
        ),
        "has_conflicts": any(
            item["conflicts"]
            for item in sessions
        ),
        "sessions": sessions,
    }


def preview_program_sessions(program):
    assignments = list(
        ProgramInstructor.objects
        .filter(program=program)
        .select_related("instructor")
    )

    return build_program_preview(
        program,
        assignments,
    )


@transaction.atomic
def activate_program(
    *,
    program_id,
    actor,
    allow_override=False,
    override_reason="",
):
    program = (
        Program.objects
        .select_for_update()
        .select_related(
            "organization",
            "service",
            "room",
        )
        .get(pk=program_id)
    )

    assignments = list(
        ProgramInstructor.objects
        .select_for_update()
        .filter(program=program)
        .select_related("instructor")
        .order_by("instructor_id")
    )

    instructor_ids = [
        assignment.instructor_id
        for assignment in assignments
    ]

    # ترتیب قفل منابع همیشه ثابت است:
    # ابتدا Room و سپس Instructorها براساس id.
    Room.objects.select_for_update().get(
        pk=program.room_id
    )

    list(
        Instructor.objects
        .select_for_update()
        .filter(id__in=instructor_ids)
        .order_by("id")
    )

    preview = build_program_preview(
        program,
        assignments,
    )

    if preview["has_conflicts"] and not allow_override:
        raise SessionConflictError(preview)

    if preview["has_conflicts"]:
        if not actor.has_perm(
            "scheduling.override_session_conflict"
        ):
            raise PermissionDenied(
                "اجازه عبور از تداخل را ندارید."
            )

        if not override_reason.strip():
            raise ValidationError({
                "override_reason": (
                    "ثبت دلیل Override الزامی است."
                )
            })

    overridden_at = timezone.now()
    created_sessions = []
    session_assignments = []

    for candidate in preview["sessions"]:
        has_conflict = candidate["has_conflict"]

        session = Session.objects.create(
            program=program,
            room=program.room,
            starts_at=candidate["starts_at"],
            ends_at=candidate["ends_at"],
            status=Session.Status.SCHEDULED,
            is_conflict_overridden=has_conflict,
            override_by=actor if has_conflict else None,
            override_reason=(
                override_reason.strip()
                if has_conflict
                else ""
            ),
            overridden_at=(
                overridden_at
                if has_conflict
                else None
            ),
        )

        created_sessions.append(session)

        for assignment in assignments:
            session_assignments.append(
                SessionInstructor(
                    session=session,
                    instructor=assignment.instructor,
                    role=assignment.role,
                    assigned_by=actor,
                    notes=assignment.notes,
                )
            )

    SessionInstructor.objects.bulk_create(
        session_assignments
    )

    program.status = Program.Status.ACTIVE
    program.save(
        update_fields=["status", "updated_at"],
    )

    return {
        "program": program,
        "created_sessions": created_sessions,
        "overridden_session_count": sum(
            session.is_conflict_overridden
            for session in created_sessions
        ),
    }