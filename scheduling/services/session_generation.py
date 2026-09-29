from datetime import datetime, timedelta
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
        if not program.weekdays:
            errors["weekdays"] = (
                "حداقل یک روز هفته انتخاب کنید."
            )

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

    if not program.weekdays:
        errors["weekdays"] = (
            "برنامه روز هفته ندارد."
        )

    if errors:
        raise ValidationError(
            errors
        )


    _validate_assignments(
        program=program,
        assignments=assignments,
    )


def _build_candidates_from_dates(
    *,
    program,
    session_dates,
):
    timezone_info = ZoneInfo(
        program.organization.timezone
    )

    candidates = []

    for session_date in session_dates:
        starts_at = datetime.combine(
            session_date,
            program.start_time,
            tzinfo=timezone_info,
        )

        ends_at = (
            starts_at
            + timedelta(
                minutes=(
                    program.duration_minutes
                ),
            )
        )

        candidates.append({
            "starts_at":
                starts_at,

            "ends_at":
                ends_at,
        })

    return candidates


def _build_count_dates(
    *,
    program,
    count,
    start_date=None,
):
    if count < 1:
        raise ValidationError({
            "session_count":
                "تعداد جلسات باید حداقل ۱ باشد."
        })

    weekdays = set(
        program.weekdays or []
    )

    if not weekdays:
        raise ValidationError({
            "weekdays":
                "حداقل یک روز هفته انتخاب کنید."
        })


    current_date = (
        start_date
        or program.start_date
    )

    dates = []

    # محافظ برای داده خراب؛
    # عملاً خیلی قبل‌تر به تعداد موردنظر می‌رسیم.
    max_scan_days = (
        max(
            count * 14,
            366,
        )
    )

    scanned = 0

    while (
        len(dates) < count
        and scanned < max_scan_days
    ):
        if (
            current_date.weekday()
            in weekdays
        ):
            dates.append(
                current_date
            )

        current_date += timedelta(
            days=1
        )

        scanned += 1


    if len(dates) != count:
        raise ValidationError({
            "weekdays":
                "امکان تولید تعداد جلسات درخواستی با این الگو وجود ندارد."
        })

    return dates


def _build_month_dates(
    program,
):
    weekdays = set(
        program.weekdays or []
    )

    if not weekdays:
        raise ValidationError({
            "weekdays":
                "حداقل یک روز هفته انتخاب کنید."
        })


    # پایان «ماه شمسی» تاریخ شروع، نه ماه میلادی
    month_end = jalali_month_end(
        program.start_date
    )


    current_date = (
        program.start_date
    )

    dates = []


    while current_date <= month_end:
        if (
            current_date.weekday()
            in weekdays
        ):
            dates.append(
                current_date
            )

        current_date += timedelta(
            days=1
        )


    if not dates:
        raise ValidationError({
            "weekdays": (
                "با روزهای انتخاب‌شده "
                "هیچ جلسه‌ای تا پایان ماه تولید نمی‌شود."
            )
        })


    return dates


def _build_legacy_dates(
    program,
):
    if (
        program.schedule_type
        == Program.ScheduleType.ONE_TIME
    ):
        return [
            program.start_date
        ]


    if not program.end_date:
        raise ValidationError({
            "end_date":
                "تاریخ پایان الزامی است."
        })


    current_date = (
        program.start_date
    )

    dates = []

    weekdays = set(
        program.weekdays or []
    )


    while (
        current_date
        <= program.end_date
    ):
        if (
            current_date.weekday()
            in weekdays
        ):
            dates.append(
                current_date
            )

        current_date += timedelta(
            days=1
        )


    if not dates:
        raise ValidationError({
            "weekdays": (
                "با روزهای انتخاب‌شده "
                "هیچ جلسه‌ای تولید نمی‌شود."
            )
        })


    return dates


def build_session_candidates(
    program,
):
    if program.schedule_type == Program.ScheduleType.ONE_TIME:
        session_dates = [program.start_date]

    elif not program.repeat_mode:
        session_dates = (
            _build_legacy_dates(
                program
            )
        )

    elif (
        program.repeat_mode
        == Program.RepeatMode.MONTH
    ):
        session_dates = (
            _build_month_dates(
                program
            )
        )

    elif (
        program.repeat_mode
        in {
            Program.RepeatMode.COUNT,
            Program.RepeatMode.OPEN,
        }
    ):
        session_dates = (
            _build_count_dates(
                program=program,
                count=(
                    program.session_count
                ),
            )
        )

    else:
        raise ValidationError({
            "repeat_mode":
                "روش ساخت جلسات معتبر نیست."
        })


    return (
        _build_candidates_from_dates(
            program=program,
            session_dates=session_dates,
        )
    )


def build_extension_candidates(
    *,
    program,
    additional_count,
):
    last_session = (
        program.sessions
        .filter(
            session_type=(
                Session.SessionType.REGULAR
            ),
        )
        .order_by(
            "-starts_at"
        )
        .first()
    )


    if last_session is None:
        raise ValidationError({
            "sessions":
                "این برنامه هنوز جلسه‌ای ندارد."
        })


    timezone_info = ZoneInfo(
        program.organization.timezone
    )


    last_date = (
        last_session.starts_at
        .astimezone(
            timezone_info
        )
        .date()
    )


    start_date = (
        last_date
        + timedelta(days=1)
    )


    session_dates = (
        _build_count_dates(
            program=program,
            count=additional_count,
            start_date=start_date,
        )
    )


    return (
        _build_candidates_from_dates(
            program=program,
            session_dates=session_dates,
        )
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
        })


    return {
        "session_count":
            len(sessions),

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