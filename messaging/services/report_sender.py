from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone

from reports.services import build_bale_report
from messaging.models import ReportDelivery, ReportSchedule
from messaging.services.bale import send_bale_text
from messaging.services.report_schedule import next_report_run


def _claim_delivery(schedule_id, scheduled_for):
    """Atomically claim one due slot and advance the schedule before I/O."""
    with transaction.atomic():
        schedule = (
            ReportSchedule.objects
            .select_for_update()
            .select_related("organization", "target", "instructor")
            .get(pk=schedule_id)
        )

        existing = ReportDelivery.objects.filter(
            schedule=schedule,
            scheduled_for=scheduled_for,
        ).first()
        if existing is not None:
            return schedule, existing, False

        # A concurrent worker may already have advanced this schedule. Never
        # interpret the new next_run_at as another due slot in the same run.
        if schedule.next_run_at and schedule.next_run_at != scheduled_for:
            return schedule, None, False

        zone = ZoneInfo(schedule.organization.timezone)
        report_date = scheduled_for.astimezone(zone).date()
        report = build_bale_report(
            organization=schedule.organization,
            report_type=schedule.report_type,
            report_date=report_date,
            shift=schedule.shift,
            instructor=schedule.instructor,
        )

        delivery = ReportDelivery.objects.create(
            organization=schedule.organization,
            schedule=schedule,
            target=schedule.target,
            report_type=schedule.report_type,
            report_date=report_date,
            scheduled_for=scheduled_for,
            message=report["text"],
            status=ReportDelivery.Status.PENDING,
        )

        schedule.next_run_at = (
            next_report_run(schedule, after=scheduled_for)
            if schedule.is_active
            else None
        )
        schedule.save(
            update_fields=["next_run_at", "updated_at"]
        )
        return schedule, delivery, True


def send_scheduled_report(schedule, *, scheduled_for=None):
    """Send one report slot at most once across concurrent workers."""
    scheduled_for = scheduled_for or schedule.next_run_at
    if scheduled_for is None:
        return None

    schedule, delivery, claimed = _claim_delivery(schedule.pk, scheduled_for)
    if delivery is None or not claimed:
        return delivery

    try:
        parts = send_bale_text(
            chat_id=schedule.target.chat_id,
            text=delivery.message,
        )
        delivery.status = ReportDelivery.Status.SUCCESS
        delivery.parts = int(parts)
        delivery.error = ""
        ReportSchedule.objects.filter(pk=schedule.pk).update(
            last_sent_at=timezone.now(),
        )
    except Exception as exc:
        delivery.status = ReportDelivery.Status.FAILED
        delivery.parts = 0
        delivery.error = str(exc)

    delivery.save(
        update_fields=["status", "parts", "error", "updated_at"]
    )
    return delivery
