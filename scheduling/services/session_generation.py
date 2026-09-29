from datetime import datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)
from django.db import transaction
from django.utils import timezone

from crm.models import (
    Attendance,
    Registration,
)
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
    has_hard_conflicts,
    lock_program_children,
)
from scheduling.services.program_schedules import find_overlapping_schedule_pair


class SessionConflictError(Exception):
    def __init__(self, preview):
        self.preview = preview
        super().__init__(
            "Session conflicts detected."
        )


def _validate_assignments(
    *,
    program,
    assignments,
):
    errors = {}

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
        instructor = (
            assignment.instructor
        )

        if not instructor.is_active:
            errors["instructors"] = (
                f"مربی «{instructor.full_name}» غیرفعال است."
            )
            break

        membership_exists = (
            OrganizationInstructor.objects
            .filter(
                organization_id=(
                    program.organization_id
                ),
                instructor_id=(
                    instructor.id
                ),
                is_active=True,
            )
            .exists()
        )

        if not membership_exists:
            errors["instructors"] = (
                f"همکاری مربی «{instructor.full_name}» "
                "با مجموعه غیرفعال است."
            )
            break

    if errors:
        raise ValidationError(
            errors
        )


def _program_schedules(program):
    schedules = []
    if getattr(program, "pk", None):
        schedules = list(
            program.schedules.all().order_by("position", "id")
        )

    if schedules:
        return schedules

    return [
        SimpleNamespace(
            id=None,
            title=getattr(program, "session_name", "") or "",
            weekdays=list(getattr(program, "weekdays", []) or []),
            start_time=program.start_time,
            duration_minutes=program.duration_minutes,
        )
    ]


def _validate_program_schedules(program, errors):
    schedules = _program_schedules(program)
    if not schedules:
        errors["schedules"] = "حداقل یک سانس برای برنامه تعریف کنید."
        return

    if program.schedule_type == Program.ScheduleType.RECURRING:
        for index, schedule in enumerate(schedules, start=1):
            if not schedule.weekdays:
                errors["schedules"] = (
                    f"برای سانس {index} حداقل یک روز هفته انتخاب کنید."
                )
                break

    overlap = find_overlapping_schedule_pair(
        schedule_type=program.schedule_type,
        schedules_data=schedules,
    )
    if overlap:
        left, right = overlap
        errors["schedules"] = (
            f"سانس‌های {left} و {right} در زمان برگزاری با هم تداخل دارند."
        )


def validate_program_for_generation(
    program,
    assignments,
):
    errors = {}

    if (
        program.status
        != Program.Status.DRAFT
    ):
        errors["status"] = (
            "فقط برنامهٔ پیش‌نویس قابل فعال‌سازی است."
        )

    if not program.organization.is_active:
        errors["organization"] = (
            "مجموعه غیرفعال است."
        )

    if not program.service.is_active:
        errors["service"] = (
            "خدمت برنامه غیرفعال است."
        )

    if not program.room.is_active:
        errors["room"] = (
            "اتاق برنامه غیرفعال است."
        )


    if program.schedule_type == Program.ScheduleType.ONE_TIME:
        if program.repeat_mode:
            errors["repeat_mode"] = (
                "برنامهٔ تک‌جلسه‌ای نباید روش ساخت جلسات داشته باشد."
            )
    # سازگاری با برنامه‌های تکرارشوندهٔ قدیمی که قبل از repeat_mode ساخته شده‌اند.
    elif not program.repeat_mode:
        if not program.end_date:
            errors["end_date"] = (
                "برای برنامهٔ تکرارشوندهٔ قدیمی تاریخ پایان الزامی است."
            )
    else:
        if (
            program.repeat_mode
            in {
                Program.RepeatMode.COUNT,
                Program.RepeatMode.OPEN,
            }
            and not program.session_count
        ):
            errors["session_count"] = (
                "تعداد جلسات الزامی است."
            )

    _validate_program_schedules(program, errors)

    if errors:
        raise ValidationError(
            errors
        )


    _validate_assignments(
        program=program,
        assignments=assignments,
    )


def validate_program_for_extension(
    program,
    assignments,
):
    errors = {}

    if (
        program.status
        != Program.Status.ACTIVE
    ):
        errors["status"] = (
            "فقط برنامه فعال قابل تمدید است."
        )

    if program.schedule_type != Program.ScheduleType.RECURRING:
        errors["schedule_type"] = (
            "فقط برنامهٔ تکرارشونده قابل تمدید است."
        )

    if (
        program.repeat_mode
        != Program.RepeatMode.OPEN
    ):
        errors["repeat_mode"] = (
            "فقط برنامه‌های «پرونده باز» قابل تمدید هستند."
        )

    if not program.organization.is_active:
        errors["organization"] = (
            "مجموعه غیرفعال است."
        )

    if not program.service.is_active:
        errors["service"] = (
            "خدمت برنامه غیرفعال است."
        )

    if not program.room.is_active:
        errors["room"] = (
            "اتاق برنامه غیرفعال است."
        )

    _validate_program_schedules(program, errors)

    if errors:
        raise ValidationError(
            errors
        )


    _validate_assignments(
        program=program,
        assignments=assignments,
    )


def _candidate_for_schedule(*, program, schedule, session_date):
    timezone_info = ZoneInfo(program.organization.timezone)
    starts_at = datetime.combine(
        session_date,
        schedule.start_time,
        tzinfo=timezone_info,
    )
    ends_at = starts_at + timedelta(minutes=schedule.duration_minutes)
    return {
        "starts_at": starts_at,
        "ends_at": ends_at,
        "schedule_id": getattr(schedule, "id", None),
        "schedule_title": getattr(schedule, "title", "") or "",
    }


def _build_candidates_from_dates(*, program, session_dates):
    # Compatibility helper: old callers target the first program shift.
    schedule = _program_schedules(program)[0]
    return [
        _candidate_for_schedule(
            program=program,
            schedule=schedule,
            session_date=session_date,
        )
        for session_date in session_dates
    ]


def _build_count_dates(*, program, count, start_date=None):
    # Compatibility helper retained for older internal callers/tests.
    if count < 1:
        raise ValidationError({
            "session_count": "تعداد جلسات باید حداقل ۱ باشد."
        })

    schedule = _program_schedules(program)[0]
    weekdays = set(schedule.weekdays or [])
    if not weekdays:
        raise ValidationError({
            "schedules": "برای سانس اول حداقل یک روز هفته انتخاب کنید."
        })

    current_date = start_date or program.start_date
    dates = []
    max_scan_days = max(count * 14, 366)
    scanned = 0
    while len(dates) < count and scanned < max_scan_days:
        if current_date.weekday() in weekdays:
            dates.append(current_date)
        current_date += timedelta(days=1)
        scanned += 1

    if len(dates) != count:
        raise ValidationError({
            "schedules": "امکان تولید تعداد جلسات درخواستی با این الگو وجود ندارد."
        })
    return dates


def _build_count_candidates(
    *,
    program,
    count,
    start_date=None,
    after_datetime=None,
):
    if count < 1:
        raise ValidationError({
            "session_count": "تعداد جلسات باید حداقل ۱ باشد."
        })

    schedules = _program_schedules(program)
    current_date = start_date or program.start_date
    candidates = []
    max_scan_days = max(count * 14, 366)
    scanned = 0

    while len(candidates) < count and scanned < max_scan_days:
        day_candidates = []
        for schedule in schedules:
            if current_date.weekday() not in set(schedule.weekdays or []):
                continue
            candidate = _candidate_for_schedule(
                program=program,
                schedule=schedule,
                session_date=current_date,
            )
            if after_datetime is not None and candidate["starts_at"] <= after_datetime:
                continue
            day_candidates.append(candidate)

        day_candidates.sort(key=lambda item: (item["starts_at"], item["ends_at"]))
        candidates.extend(day_candidates)
        current_date += timedelta(days=1)
        scanned += 1

    if len(candidates) < count:
        raise ValidationError({
            "schedules": "امکان تولید تعداد جلسات درخواستی با سانس‌های برنامه وجود ندارد."
        })

    return candidates[:count]


def _build_month_candidates(program):
    schedules = _program_schedules(program)
    month_end = jalali_month_end(program.start_date)
    current_date = program.start_date
    candidates = []

    while current_date <= month_end:
        for schedule in schedules:
            if current_date.weekday() in set(schedule.weekdays or []):
                candidates.append(
                    _candidate_for_schedule(
                        program=program,
                        schedule=schedule,
                        session_date=current_date,
                    )
                )
        current_date += timedelta(days=1)

    candidates.sort(key=lambda item: (item["starts_at"], item["ends_at"]))
    if not candidates:
        raise ValidationError({
            "schedules": (
                "با سانس‌های انتخاب‌شده هیچ جلسه‌ای تا پایان ماه تولید نمی‌شود."
            )
        })
    return candidates


def _build_legacy_candidates(program):
    if not program.end_date:
        raise ValidationError({"end_date": "تاریخ پایان الزامی است."})

    schedules = _program_schedules(program)
    current_date = program.start_date
    candidates = []
    while current_date <= program.end_date:
        for schedule in schedules:
            if current_date.weekday() in set(schedule.weekdays or []):
                candidates.append(
                    _candidate_for_schedule(
                        program=program,
                        schedule=schedule,
                        session_date=current_date,
                    )
                )
        current_date += timedelta(days=1)

    candidates.sort(key=lambda item: (item["starts_at"], item["ends_at"]))
    if not candidates:
        raise ValidationError({
            "schedules": "با سانس‌های انتخاب‌شده هیچ جلسه‌ای تولید نمی‌شود."
        })
    return candidates


def build_session_candidates(program):
    schedules = _program_schedules(program)

    if program.schedule_type == Program.ScheduleType.ONE_TIME:
        candidates = [
            _candidate_for_schedule(
                program=program,
                schedule=schedule,
                session_date=program.start_date,
            )
            for schedule in schedules
        ]
        return sorted(candidates, key=lambda item: (item["starts_at"], item["ends_at"]))

    if not program.repeat_mode:
        return _build_legacy_candidates(program)

    if program.repeat_mode == Program.RepeatMode.MONTH:
        return _build_month_candidates(program)

    if program.repeat_mode in {Program.RepeatMode.COUNT, Program.RepeatMode.OPEN}:
        return _build_count_candidates(
            program=program,
            count=program.session_count,
        )

    raise ValidationError({
        "repeat_mode": "روش ساخت جلسات معتبر نیست."
    })


def build_extension_candidates(*, program, additional_count):
    last_session = (
        program.sessions
        .filter(session_type=Session.SessionType.REGULAR)
        .order_by("-starts_at")
        .first()
    )
    if last_session is None:
        raise ValidationError({
            "sessions": "این برنامه هنوز جلسه‌ای ندارد."
        })

    timezone_info = ZoneInfo(program.organization.timezone)
    last_local = last_session.starts_at.astimezone(timezone_info)
    return _build_count_candidates(
        program=program,
        count=additional_count,
        start_date=last_local.date(),
        after_datetime=last_session.starts_at,
    )


def _build_preview(
    *,
    program,
    assignments,
    candidates,
):
    instructor_ids = {
        assignment.instructor_id
        for assignment in assignments
    }


    conflicts = (
        find_candidate_conflicts(
            program=program,
            candidates=candidates,
            instructor_ids=(
                instructor_ids
            ),
        )
    )


    sessions = []


    for (
        candidate,
        session_conflicts,
    ) in zip(
        candidates,
        conflicts,
        strict=True,
    ):
        sessions.append({
            "starts_at":
                candidate[
                    "starts_at"
                ],

            "ends_at":
                candidate[
                    "ends_at"
                ],

            "has_conflict":
                bool(
                    session_conflicts
                ),

            "conflicts":
                session_conflicts,

            "schedule_id":
                candidate.get("schedule_id"),

            "schedule_title":
                candidate.get("schedule_title", ""),
        })


    return {
        "session_count":
            len(sessions),

        "schedule_count":
            len(_program_schedules(program)),

        "conflict_count":
            sum(
                bool(
                    item["conflicts"]
                )
                for item in sessions
            ),

        "has_conflicts":
            any(
                item["conflicts"]
                for item in sessions
            ),

        "sessions":
            sessions,
    }


def build_program_preview(
    program,
    assignments,
):
    validate_program_for_generation(
        program,
        assignments,
    )


    candidates = (
        build_session_candidates(
            program
        )
    )


    return _build_preview(
        program=program,
        assignments=assignments,
        candidates=candidates,
    )


def preview_program_sessions(
    program,
):
    assignments = list(
        ProgramInstructor.objects
        .filter(
            program=program
        )
        .select_related(
            "instructor"
        )
    )


    return build_program_preview(
        program,
        assignments,
    )


def preview_program_extension(
    *,
    program,
    additional_count,
):
    assignments = list(
        ProgramInstructor.objects
        .filter(
            program=program
        )
        .select_related(
            "instructor"
        )
    )


    validate_program_for_extension(
        program,
        assignments,
    )


    candidates = (
        build_extension_candidates(
            program=program,
            additional_count=(
                additional_count
            ),
        )
    )


    preview = _build_preview(
        program=program,
        assignments=assignments,
        candidates=candidates,
    )


    preview[
        "additional_count"
    ] = additional_count


    preview[
        "current_session_count"
    ] = (
        program.session_count
        or program.sessions.filter(
            session_type=(
                Session.SessionType.REGULAR
            )
        ).count()
    )


    return preview


def _create_sessions(
    *,
    program,
    assignments,
    preview,
    actor,
    allow_override,
    override_reason,
):
    overridden_at = (
        timezone.now()
    )


    created_sessions = []

    session_assignments = []


    for candidate in (
        preview["sessions"]
    ):
        has_conflict = (
            candidate[
                "has_conflict"
            ]
        )


        session = (
            Session.objects.create(
                program=program,
                room=program.room,
                starts_at=(
                    candidate[
                        "starts_at"
                    ]
                ),
                ends_at=(
                    candidate[
                        "ends_at"
                    ]
                ),
                status=(
                    Session.Status.SCHEDULED
                ),
                session_type=(
                    Session.SessionType.REGULAR
                ),
                is_conflict_overridden=(
                    has_conflict
                ),
                override_by=(
                    actor
                    if has_conflict
                    else None
                ),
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
        )


        created_sessions.append(
            session
        )


        for assignment in assignments:
            session_assignments.append(
                SessionInstructor(
                    session=session,
                    instructor=(
                        assignment.instructor
                    ),
                    role=(
                        assignment.role
                    ),
                    assigned_by=actor,
                    notes=(
                        assignment.notes
                    ),
                )
            )


    SessionInstructor.objects.bulk_create(
        session_assignments
    )


    return created_sessions


def _create_attendance_for_sessions(
    *,
    program,
    sessions,
):
    if not sessions:
        return


    registrations = list(
        Registration.objects
        .filter(
            program=program,
            status=(
                Registration.Status.CONFIRMED
            ),
        )
        .select_related(
            "child"
        )
    )


    if not registrations:
        return


    records = []


    for session in sessions:
        for registration in registrations:
            records.append(
                Attendance(
                    registration=(
                        registration
                    ),
                    child=(
                        registration.child
                    ),
                    program=program,
                    session=session,
                    status=(
                        Attendance
                        .Status
                        .UNMARKED
                    ),
                )
            )


    Attendance.objects.bulk_create(
        records,
        ignore_conflicts=True,
    )


def _check_override_permission(
    *,
    preview,
    actor,
    allow_override,
    override_reason,
):
    all_conflicts = [
        conflict
        for session in preview.get("sessions", [])
        for conflict in session.get("conflicts", [])
    ]

    if (
        preview["has_conflicts"]
        and (
            has_hard_conflicts(all_conflicts)
            or not allow_override
        )
    ):
        raise SessionConflictError(
            preview
        )


    if not preview["has_conflicts"]:
        return


    if not actor.has_perm(
        "scheduling.override_session_conflict"
    ):
        raise PermissionDenied(
            "اجازه عبور از تداخل را ندارید."
        )


    if not override_reason.strip():
        raise ValidationError({
            "override_reason":
                "ثبت دلیل Override الزامی است."
        })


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
        .get(
            pk=program_id
        )
    )


    assignments = list(
        ProgramInstructor.objects
        .select_for_update()
        .filter(
            program=program
        )
        .select_related(
            "instructor"
        )
        .order_by(
            "instructor_id"
        )
    )


    instructor_ids = [
        assignment.instructor_id
        for assignment in assignments
    ]


    Room.objects.select_for_update().get(
        pk=program.room_id
    )


    list(
        Instructor.objects
        .select_for_update()
        .filter(
            id__in=instructor_ids
        )
        .order_by("id")
    )

    lock_program_children(program.id)


    preview = (
        build_program_preview(
            program,
            assignments,
        )
    )


    _check_override_permission(
        preview=preview,
        actor=actor,
        allow_override=allow_override,
        override_reason=(
            override_reason
        ),
    )


    created_sessions = (
        _create_sessions(
            program=program,
            assignments=assignments,
            preview=preview,
            actor=actor,
            allow_override=(
                allow_override
            ),
            override_reason=(
                override_reason
            ),
        )
    )


    timezone_info = ZoneInfo(
        program.organization.timezone
    )


    last_date = (
        created_sessions[-1]
        .starts_at
        .astimezone(
            timezone_info
        )
        .date()
    )


    program.status = (
        Program.Status.ACTIVE
    )

    program.end_date = (
        last_date
    )


    update_fields = [
        "status",
        "end_date",
        "updated_at",
    ]


    if (
        program.repeat_mode
        == Program.RepeatMode.MONTH
    ):
        program.session_count = (
            len(
                created_sessions
            )
        )

        update_fields.append(
            "session_count"
        )


    program.save(
        update_fields=(
            update_fields
        ),
    )


    return {
        "program":
            program,

        "created_sessions":
            created_sessions,

        "overridden_session_count":
            sum(
                session
                .is_conflict_overridden
                for session
                in created_sessions
            ),
    }


@transaction.atomic
def extend_program(
    *,
    program_id,
    additional_count,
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
        .get(
            pk=program_id
        )
    )


    assignments = list(
        ProgramInstructor.objects
        .select_for_update()
        .filter(
            program=program
        )
        .select_related(
            "instructor"
        )
        .order_by(
            "instructor_id"
        )
    )


    validate_program_for_extension(
        program,
        assignments,
    )


    instructor_ids = [
        assignment.instructor_id
        for assignment in assignments
    ]


    Room.objects.select_for_update().get(
        pk=program.room_id
    )


    list(
        Instructor.objects
        .select_for_update()
        .filter(
            id__in=instructor_ids
        )
        .order_by("id")
    )

    lock_program_children(program.id)


    candidates = (
        build_extension_candidates(
            program=program,
            additional_count=(
                additional_count
            ),
        )
    )


    preview = _build_preview(
        program=program,
        assignments=assignments,
        candidates=candidates,
    )


    preview[
        "additional_count"
    ] = additional_count


    _check_override_permission(
        preview=preview,
        actor=actor,
        allow_override=(
            allow_override
        ),
        override_reason=(
            override_reason
        ),
    )


    created_sessions = (
        _create_sessions(
            program=program,
            assignments=assignments,
            preview=preview,
            actor=actor,
            allow_override=(
                allow_override
            ),
            override_reason=(
                override_reason
            ),
        )
    )


    _create_attendance_for_sessions(
        program=program,
        sessions=created_sessions,
    )


    timezone_info = ZoneInfo(
        program.organization.timezone
    )


    last_date = (
        created_sessions[-1]
        .starts_at
        .astimezone(
            timezone_info
        )
        .date()
    )


    program.session_count = (
        (program.session_count or 0)
        + additional_count
    )

    program.end_date = (
        last_date
    )


    program.save(
        update_fields=[
            "session_count",
            "end_date",
            "updated_at",
        ]
    )


    return {
        "program":
            program,

        "created_sessions":
            created_sessions,

        "overridden_session_count":
            sum(
                session
                .is_conflict_overridden
                for session
                in created_sessions
            ),
    }