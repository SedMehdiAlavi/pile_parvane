from django.db import transaction
from django.utils import timezone

from crm.models import Attendance
from messaging.services.notifications import notify_program_cancelled
from scheduling.models import Program, Session


@transaction.atomic
def deactivate_service(*, service, actor):
    """Deactivate a service without deleting history.

    All non-final programs are cancelled and every future scheduled session is
    cancelled atomically. New registrations are closed at the same time.
    """
    from operations.models import Service

    locked = Service.objects.select_for_update().get(pk=service.pk)
    now = timezone.now()

    programs = list(
        Program.objects.select_for_update()
        .filter(service=locked)
        .exclude(status__in=[Program.Status.COMPLETED, Program.Status.CANCELLED])
        .select_related("organization")
        .order_by("id")
    )
    program_ids = [program.id for program in programs]

    sessions = list(
        Session.objects.select_for_update()
        .filter(
            program_id__in=program_ids,
            status=Session.Status.SCHEDULED,
            starts_at__gte=now,
        )
        .select_related("program", "program__organization", "room")
        .order_by("id")
    )
    session_ids = [session.id for session in sessions]

    for session in sessions:
        session.status = Session.Status.CANCELLED
        session.cancelled_at = now
        session.cancelled_by = actor
        session.cancellation_reason = "لغو خودکار به‌دلیل غیرفعال‌شدن دسته‌بندی خدمات"
        session.save(
            update_fields=[
                "status",
                "cancelled_at",
                "cancelled_by",
                "cancellation_reason",
                "updated_at",
            ]
        )

    if session_ids:
        Attendance.objects.filter(session_id__in=session_ids).exclude(
            status=Attendance.Status.CANCELLED
        ).update(status=Attendance.Status.CANCELLED)

    for program in programs:
        program.status = Program.Status.CANCELLED
        program.save(update_fields=["status", "updated_at"])
        notify_program_cancelled(
            program=program,
            reason="دسته‌بندی خدمات مربوط به این خدمت غیرفعال شد.",
        )

    locked.is_active = False
    locked.registration_open = False
    locked.save(update_fields=["is_active", "registration_open", "updated_at"])

    return {
        "service": locked,
        "cancelled_program_count": len(programs),
        "cancelled_session_count": len(sessions),
    }
