from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)
from django.db import transaction
from django.utils import timezone

from operations.models import Instructor, Room
from scheduling.models import (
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


def preview_session_reschedule(
    *,
    session,
    room,
    starts_at,
    ends_at,
):
    if session.status != Session.Status.SCHEDULED:
        raise ValidationError({
            "status": (
                "فقط جلسهٔ زمان‌بندی‌شده قابل تغییر است."
            )
        })

    if room.organization_id != (
        session.program.organization_id
    ):
        raise ValidationError({
            "room_id": (
                "اتاق باید متعلق به مجموعهٔ جلسه باشد."
            )
        })

    if not room.is_active:
        raise ValidationError({
            "room_id": "اتاق انتخاب‌شده غیرفعال است."
        })

    if ends_at <= starts_at:
        raise ValidationError({
            "ends_at": (
                "زمان پایان باید بعد از زمان شروع باشد."
            )
        })

    instructor_ids = set(
        session.instructor_assignments.values_list(
            "instructor_id",
            flat=True,
        )
    )

    conflicts = find_session_conflicts(
        organization_id=(
            session.program.organization_id
        ),
        room=room,
        starts_at=starts_at,
        ends_at=ends_at,
        instructor_ids=instructor_ids,
        exclude_session_id=session.id,
        program_id=session.program_id,
    )

    return {
        "session_id": session.id,
        "room": {
            "id": room.id,
            "title": room.title,
        },
        "starts_at": starts_at,
        "ends_at": ends_at,
        "has_conflicts": bool(conflicts),
        "conflicts": conflicts,
    }


@transaction.atomic
def reschedule_session(
    *,
    session_id,
    room_id,
    starts_at,
    ends_at,
    actor,
    allow_override=False,
    override_reason="",
):
    session = (
        Session.objects
        .select_for_update()
        .select_related(
            "program",
            "program__organization",
            "room",
        )
        .get(pk=session_id)
    )

    if session.status != Session.Status.SCHEDULED:
        raise ValidationError({
            "status": (
                "فقط جلسهٔ زمان‌بندی‌شده قابل تغییر است."
            )
        })

    room_ids = sorted({
        session.room_id,
        room_id,
    })

    locked_rooms = {
        room.id: room
        for room in (
            Room.objects
            .select_for_update()
            .filter(id__in=room_ids)
            .order_by("id")
        )
    }

    room = locked_rooms.get(room_id)

    if room is None:
        raise ValidationError({
            "room_id": "اتاق انتخاب‌شده وجود ندارد."
        })

    assignments = list(
        SessionInstructor.objects
        .select_for_update()
        .filter(session=session)
        .select_related("instructor")
        .order_by("instructor_id")
    )

    instructor_ids = [
        assignment.instructor_id
        for assignment in assignments
    ]

    list(
        Instructor.objects
        .select_for_update()
        .filter(id__in=instructor_ids)
        .order_by("id")
    )

    lock_program_children(session.program_id)

    preview = preview_session_reschedule(
        session=session,
        room=room,
        starts_at=starts_at,
        ends_at=ends_at,
    )

    if preview["has_conflicts"] and (
        has_hard_conflicts(preview["conflicts"]) or not allow_override
    ):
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

    old_room_id = (
        session.room_id
    )

    old_room_title = session.room.title

    old_starts_at = (
        session.starts_at
    )

    old_ends_at = (
        session.ends_at
    )
    
    session.room = room
    session.starts_at = starts_at
    session.ends_at = ends_at

    session.is_conflict_overridden = bool(
        preview["has_conflicts"]
    )

    if preview["has_conflicts"]:
        session.override_by = actor
        session.override_reason = override_reason.strip()
        session.overridden_at = timezone.now()
    else:
        session.override_by = None
        session.override_reason = ""
        session.overridden_at = None

    session.full_clean()
    session.save()
    
    if preview["has_conflicts"]:
        audit_log(
            action=(
                AuditLog.Action.OVERRIDE
            ),
            actor=actor,
            organization=(
                session
                .program
                .organization
            ),
            obj=session,
            message=(
                "جابجایی جلسه با Override تداخل"
            ),
            changes={
                "room_id": {
                    "from":
                        old_room_id,

                    "to":
                        session.room_id,
                },

                "starts_at": {
                    "from":
                        old_starts_at.isoformat(),

                    "to":
                        session.starts_at.isoformat(),
                },

                "ends_at": {
                    "from":
                        old_ends_at.isoformat(),

                    "to":
                        session.ends_at.isoformat(),
                },
            },
            metadata={
                "override_reason":
                    session.override_reason,

                "conflicts":
                    preview["conflicts"],
            },
        )

    from messaging.services.notifications import notify_session_rescheduled
    notify_session_rescheduled(
        session=session,
        old_starts_at=old_starts_at,
        old_room_title=old_room_title,
    )

    return session


@transaction.atomic
def cancel_session(*, session_id):
    session = (
        Session.objects
        .select_for_update()
        .select_related("program", "program__organization", "room")
        .get(pk=session_id)
    )

    if session.status != Session.Status.SCHEDULED:
        raise ValidationError({
            "status": (
                "فقط جلسهٔ زمان‌بندی‌شده قابل لغو است."
            )
        })

    session.status = Session.Status.CANCELLED
    session.save(
        update_fields=["status", "updated_at"],
    )

    from messaging.services.notifications import notify_session_cancelled
    notify_session_cancelled(session=session)

    return session


@transaction.atomic
def complete_session(
    *,
    session_id,
):
    session = (
        Session.objects
        .select_for_update()
        .select_related(
            "original_session",
        )
        .get(pk=session_id)
    )


    if (
        session.status
        != Session.Status.SCHEDULED
    ):
        raise ValidationError({
            "status":
                "فقط جلسهٔ زمان‌بندی‌شده قابل تکمیل است."
        })


    session.status = (
        Session.Status.COMPLETED
    )

    session.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )


    if (
        session.session_type
        == Session.SessionType.MAKEUP
        and session.original_session_id
    ):
        original = (
            Session.objects
            .select_for_update()
            .get(
                pk=(
                    session
                    .original_session_id
                )
            )
        )

        original.makeup_status = (
            Session.MakeupStatus.COMPLETED
        )

        original.save(
            update_fields=[
                "makeup_status",
                "updated_at",
            ]
        )


    return session