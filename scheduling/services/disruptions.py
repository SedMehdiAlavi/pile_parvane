from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from crm.models import Attendance
from operations.models import (
    Instructor,
    OrganizationInstructor,
    Room,
)
from scheduling.models import (
    Disruption,
    Session,
    SessionInstructor,
)
from scheduling.services.conflicts import (
    find_session_conflicts,
    has_hard_conflicts,
    lock_program_children,
)
from scheduling.services.session_generation import (
    SessionConflictError,
)
from core.models import AuditLog
from core.services import audit_log


def find_affected_sessions(
    *,
    organization,
    scope,
    starts_at,
    ends_at,
    affects_all=False,
    room_ids=None,
    instructor_ids=None,
    session_ids=None,
):
    room_ids = set(
        room_ids or []
    )

    instructor_ids = set(
        instructor_ids or []
    )

    session_ids = set(
        session_ids or []
    )


    queryset = (
        Session.objects
        .filter(
            program__organization=organization,
            status=Session.Status.SCHEDULED,
        )
        .select_related(
            "program",
            "room",
        )
        .prefetch_related(
            "instructor_assignments",
        )
    )


    if scope == Disruption.Scope.SESSION:
        if not session_ids:
            raise ValidationError({
                "session_ids":
                    "حداقل یک جلسه را انتخاب کنید."
            })

        return queryset.filter(
            id__in=session_ids
        ).distinct()


    queryset = queryset.filter(
        starts_at__lt=ends_at,
        ends_at__gt=starts_at,
    )


    if affects_all:
        return queryset.distinct()


    filters = Q()


    if room_ids:
        filters |= Q(
            room_id__in=room_ids
        )


    if instructor_ids:
        filters |= Q(
            instructor_assignments__instructor_id__in=(
                instructor_ids
            )
        )


    if not filters:
        raise ValidationError({
            "affects_all":
                "اتاق، مربی یا گزینه تمام جلسات را انتخاب کنید."
        })


    return queryset.filter(
        filters
    ).distinct()


@transaction.atomic
def cancel_session_for_makeup(
    *,
    session,
    disruption,
    actor,
):
    session = (
        Session.objects
        .select_for_update()
        .select_related(
            "program",
            "program__organization",
            "room",
        )
        .get(pk=session.pk)
    )


    if (
        session.status
        != Session.Status.SCHEDULED
    ):
        return session


    if (
        session.program.organization_id
        != disruption.organization_id
    ):
        raise ValidationError({
            "disruption":
                "اختلال متعلق به مجموعه این جلسه نیست."
        })


    session.status = (
        Session.Status.CANCELLED
    )

    session.disruption = disruption

    session.makeup_status = (
        Session.MakeupStatus.PENDING
    )

    session.cancelled_at = (
        timezone.now()
    )

    session.cancelled_by = actor

    session.cancellation_reason = (
        disruption.reason
    )


    session.full_clean()

    session.save(
        update_fields=[
            "status",
            "disruption",
            "makeup_status",
            "cancelled_at",
            "cancelled_by",
            "cancellation_reason",
            "updated_at",
        ]
    )


    Attendance.objects.filter(
        session=session,
    ).update(
        status=Attendance.Status.CANCELLED,
        recorded_by=actor,
        updated_at=timezone.now(),
    )

    from messaging.services.notifications import notify_session_cancelled
    notify_session_cancelled(session=session)

    return session


def _lock_disruption_resources(
    *,
    organization,
    scope,
    affects_all,
    room_ids,
    instructor_ids,
    session_ids,
):
    room_ids = set(room_ids or [])
    instructor_ids = set(instructor_ids or [])

    if affects_all:
        room_ids.update(
            Room.objects.filter(organization=organization)
            .values_list("id", flat=True)
        )
        membership_ids = (
            OrganizationInstructor.objects.filter(
                organization=organization,
                is_active=True,
            ).values_list("instructor_id", flat=True)
        )
        instructor_ids.update(membership_ids)
        instructor_ids.update(
            Instructor.objects.filter(
                external_organization=organization, is_active=True
            ).values_list("id", flat=True)
        )

    if scope == Disruption.Scope.SESSION and session_ids:
        selected_sessions = list(
            Session.objects.select_for_update()
            .filter(
                id__in=session_ids,
                program__organization=organization,
                status=Session.Status.SCHEDULED,
            )
            .prefetch_related("instructor_assignments")
            .order_by("id")
        )

        if len(selected_sessions) != len(set(session_ids)):
            raise ValidationError({
                "session_ids":
                    "یکی از جلسات معتبر نیست یا دیگر زمان‌بندی‌شده نیست."
            })

        for session in selected_sessions:
            room_ids.add(session.room_id)
            instructor_ids.update(
                assignment.instructor_id
                for assignment in session.instructor_assignments.all()
            )

    if room_ids:
        locked_rooms = list(
            Room.objects.select_for_update()
            .filter(
                id__in=room_ids,
                organization=organization,
            )
            .order_by("id")
        )
        if len(locked_rooms) != len(room_ids):
            raise ValidationError({
                "room_ids":
                    "یکی از اتاق‌ها متعلق به این مجموعه نیست."
            })

    if instructor_ids:
        valid_ids = {
            instructor.pk for instructor in Instructor.objects.filter(pk__in=instructor_ids)
            if instructor.is_available_for_organization(organization.pk)
        }
        if valid_ids != instructor_ids:
            raise ValidationError({
                "instructor_ids":
                    "یکی از مربیان همکاری فعال با مجموعه ندارد."
            })

        list(
            Instructor.objects.select_for_update()
            .filter(id__in=sorted(instructor_ids))
            .order_by("id")
        )


@transaction.atomic
def create_disruption(
    *,
    organization,
    disruption_type,
    scope,
    starts_at,
    ends_at,
    reason,
    actor,
    affects_all=False,
    room_ids=None,
    instructor_ids=None,
    session_ids=None,
    follow_up_by=None,
):
    if (
        not actor.is_superuser
        and actor.organization_id
        != organization.id
    ):
        raise PermissionDenied(
            "اجازه ثبت اختلال برای این مجموعه را ندارید."
        )


    if ends_at <= starts_at:
        raise ValidationError({
            "ends_at":
                "زمان پایان باید بعد از زمان شروع باشد."
        })


    room_ids = list(room_ids or [])
    instructor_ids = list(instructor_ids or [])
    session_ids = list(session_ids or [])

    _lock_disruption_resources(
        organization=organization,
        scope=scope,
        affects_all=affects_all,
        room_ids=room_ids,
        instructor_ids=instructor_ids,
        session_ids=session_ids,
    )


    disruption = Disruption(
        organization=organization,
        disruption_type=disruption_type,
        scope=scope,
        starts_at=starts_at,
        ends_at=ends_at,
        affects_all=affects_all,
        reason=reason.strip(),
        created_by=actor,
        follow_up_by=follow_up_by,
    )


    disruption.full_clean()
    disruption.save()


    if room_ids:
        rooms = list(
            Room.objects.filter(
                id__in=room_ids,
                organization=organization,
            )
        )

        if (
            len(rooms)
            != len(set(room_ids))
        ):
            raise ValidationError({
                "room_ids":
                    "یکی از اتاق‌ها متعلق به این مجموعه نیست."
            })

        disruption.rooms.set(
            rooms
        )


    if instructor_ids:
        instructors = [
            instructor for instructor in Instructor.objects.filter(id__in=instructor_ids)
            if instructor.is_available_for_organization(organization.pk)
        ]

        if (
            len(instructors)
            != len(set(instructor_ids))
        ):
            raise ValidationError({
                "instructor_ids":
                    "یکی از مربیان همکاری فعال با مجموعه ندارد."
            })

        disruption.instructors.set(
            instructors
        )


    sessions = list(
        find_affected_sessions(
            organization=organization,
            scope=scope,
            starts_at=starts_at,
            ends_at=ends_at,
            affects_all=affects_all,
            room_ids=room_ids,
            instructor_ids=instructor_ids,
            session_ids=session_ids,
        )
    )


    if not sessions:
        raise ValidationError({
            "sessions":
                "جلسه‌ای تحت تأثیر این اختلال پیدا نشد."
        })


    for session in sessions:
        cancel_session_for_makeup(
            session=session,
            disruption=disruption,
            actor=actor,
        )


    return disruption


def preview_makeup_session(
    *,
    original_session,
    room,
    starts_at,
    ends_at,
):
    if (
        original_session.status
        != Session.Status.CANCELLED
    ):
        raise ValidationError({
            "status":
                "فقط جلسه لغوشده می‌تواند جلسه جبرانی داشته باشد."
        })


    if (
        original_session.makeup_status
        not in {
            Session.MakeupStatus.NOT_REQUIRED,
            Session.MakeupStatus.PENDING,
            Session.MakeupStatus.PROPOSED,
        }
    ):
        raise ValidationError({
            "makeup_status":
                "این جلسه در وضعیت قابل برنامه‌ریزی جبرانی نیست."
        })


    if (
        room.organization_id
        != original_session.program.organization_id
    ):
        raise ValidationError({
            "room_id":
                "اتاق باید متعلق به مجموعه خدمت باشد."
        })


    if not room.is_active:
        raise ValidationError({
            "room_id":
                "اتاق انتخاب‌شده غیرفعال است."
        })


    if ends_at <= starts_at:
        raise ValidationError({
            "ends_at":
                "زمان پایان باید بعد از زمان شروع باشد."
        })


    instructor_ids = set(
        original_session
        .instructor_assignments
        .values_list(
            "instructor_id",
            flat=True,
        )
    )


    conflicts = find_session_conflicts(
        organization_id=(
            original_session
            .program
            .organization_id
        ),
        room=room,
        starts_at=starts_at,
        ends_at=ends_at,
        instructor_ids=instructor_ids,
        program_id=original_session.program_id,
    )


    return {
        "original_session_id":
            original_session.id,

        "room": {
            "id": room.id,
            "title": room.title,
        },

        "starts_at":
            starts_at,

        "ends_at":
            ends_at,

        "has_conflicts":
            bool(conflicts),

        "conflicts":
            conflicts,
    }


@transaction.atomic
def create_makeup_session(
    *,
    original_session_id,
    room_id,
    starts_at,
    ends_at,
    actor,
    allow_override=False,
    override_reason="",
):
    original = (
        Session.objects
        .select_for_update()
        .select_related(
            "program",
            "program__organization",
            "room",
            "disruption",
        )
        .get(
            pk=original_session_id
        )
    )


    if (
        original.status
        != Session.Status.CANCELLED
    ):
        raise ValidationError({
            "status":
                "جلسه اصلی باید لغوشده باشد."
        })


    if (
        original.makeup_status
        not in {
            Session.MakeupStatus.NOT_REQUIRED,
            Session.MakeupStatus.PENDING,
            Session.MakeupStatus.PROPOSED,
        }
    ):
        raise ValidationError({
            "makeup_status":
                "این جلسه در انتظار جبرانی نیست."
        })


    existing_makeup = (
        Session.objects
        .filter(
            original_session=original,
        )
        .exclude(
            status=Session.Status.CANCELLED
        )
        .exists()
    )


    if existing_makeup:
        raise ValidationError({
            "original_session":
                "برای این جلسه قبلاً جبرانی فعال ساخته شده است."
        })


    room = (
        Room.objects
        .select_for_update()
        .filter(
            pk=room_id,
        )
        .first()
    )


    if room is None:
        raise ValidationError({
            "room_id":
                "اتاق پیدا نشد."
        })


    assignments = list(
        SessionInstructor.objects
        .select_for_update()
        .filter(
            session=original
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


    list(
        Instructor.objects
        .select_for_update()
        .filter(
            id__in=instructor_ids
        )
        .order_by("id")
    )

    lock_program_children(original.program_id)


    preview = preview_makeup_session(
        original_session=original,
        room=room,
        starts_at=starts_at,
        ends_at=ends_at,
    )


    if (
        preview["has_conflicts"]
        and (
            has_hard_conflicts(preview["conflicts"])
            or not allow_override
        )
    ):
        raise SessionConflictError(
            preview
        )


    if preview["has_conflicts"]:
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


    makeup = Session(
        program=original.program,
        room=room,
        starts_at=starts_at,
        ends_at=ends_at,
        status=Session.Status.SCHEDULED,
        session_type=Session.SessionType.MAKEUP,
        original_session=original,
        disruption=original.disruption,
        makeup_status=(
            Session.MakeupStatus.NOT_REQUIRED
        ),
        is_conflict_overridden=(
            preview["has_conflicts"]
        ),
    )


    if preview["has_conflicts"]:
        makeup.override_by = actor
        makeup.override_reason = (
            override_reason.strip()
        )
        makeup.overridden_at = (
            timezone.now()
        )


    makeup.full_clean()
    makeup.save()

    if preview["has_conflicts"]:
        audit_log(
            action=AuditLog.Action.OVERRIDE,
            actor=actor,
            organization=(
                original
                .program
                .organization
            ),
            obj=makeup,
            message=(
                "ساخت جلسه جبرانی با Override تداخل"
            ),
            metadata={
                "original_session_id":
                    original.id,

                "override_reason":
                    override_reason.strip(),

                "conflicts":
                    preview["conflicts"],
            },
        )


    new_assignments = []

    for assignment in assignments:
        new_assignment = SessionInstructor(
            session=makeup,
            instructor=assignment.instructor,
            role=assignment.role,
            assigned_by=actor,
            notes=assignment.notes,
        )

        new_assignment.full_clean()

        new_assignments.append(
            new_assignment
        )


    SessionInstructor.objects.bulk_create(
        new_assignments
    )


    original_attendance = list(
        Attendance.objects
        .filter(
            session=original
        )
        .select_related(
            "registration",
            "child",
            "program",
        )
    )


    new_attendance = []

    for attendance in original_attendance:
        new_attendance.append(
            Attendance(
                registration=(
                    attendance.registration
                ),
                child=attendance.child,
                program=attendance.program,
                session=makeup,
                status=(
                    Attendance.Status.UNMARKED
                ),
                note=(
                    f"جلسه جبرانی جلسه "
                    f"#{original.id}"
                ),
            )
        )


    Attendance.objects.bulk_create(
        new_attendance,
        ignore_conflicts=True,
    )


    original.makeup_status = (
        Session.MakeupStatus.SCHEDULED
    )

    original.save(
        update_fields=[
            "makeup_status",
            "updated_at",
        ]
    )

    from messaging.services.notifications import notify_makeup_scheduled
    notify_makeup_scheduled(session=makeup)

    return makeup


@transaction.atomic
def waive_makeup(
    *,
    session_id,
    actor,
    reason,
):
    session = (
        Session.objects
        .select_for_update()
        .select_related(
            "program",
        )
        .get(pk=session_id)
    )


    if (
        session.status
        != Session.Status.CANCELLED
    ):
        raise ValidationError({
            "status":
                "فقط جلسه لغوشده قابل صرف‌نظر از جبرانی است."
        })


    if (
        session.makeup_status
        not in {
            Session.MakeupStatus.PENDING,
            Session.MakeupStatus.PROPOSED,
        }
    ):
        raise ValidationError({
            "makeup_status":
                "وضعیت جبرانی این جلسه قابل تغییر نیست."
        })


    reason = reason.strip()

    if not reason:
        raise ValidationError({
            "reason":
                "ثبت دلیل الزامی است."
        })


    session.makeup_status = (
        Session.MakeupStatus.WAIVED
    )

    session.cancellation_reason = (
        f"{session.cancellation_reason}\n"
        f"عدم برگزاری جبرانی: {reason}"
    ).strip()


    session.save(
        update_fields=[
            "makeup_status",
            "cancellation_reason",
            "updated_at",
        ]
    )


    return session


@transaction.atomic
def resolve_disruption(
    *,
    disruption_id,
    actor,
):
    disruption = (
        Disruption.objects
        .select_for_update()
        .get(
            pk=disruption_id
        )
    )


    pending = (
        disruption
        .affected_sessions
        .filter(
            makeup_status__in=[
                Session.MakeupStatus.PENDING,
                Session.MakeupStatus.PROPOSED,
                Session.MakeupStatus.SCHEDULED,
            ]
        )
        .exists()
    )


    if pending:
        raise ValidationError({
            "status":
                "تا تعیین تکلیف همه جلسات جبرانی، اختلال قابل بستن نیست."
        })


    disruption.status = (
        Disruption.Status.RESOLVED
    )

    disruption.resolved_at = (
        timezone.now()
    )

    disruption.resolved_by = actor


    disruption.save(
        update_fields=[
            "status",
            "resolved_at",
            "resolved_by",
            "updated_at",
        ]
    )


    return disruption