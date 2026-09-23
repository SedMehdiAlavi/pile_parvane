from django.core.management.base import BaseCommand
from django.utils import timezone

from messaging.models import ReportSchedule
from messaging.services.report_schedule import next_report_run
from messaging.services.report_sender import send_scheduled_report


class Command(BaseCommand):
    help = "Send due scheduled reports safely and idempotently"

    def handle(self, *args, **options):
        now = timezone.now()

        for schedule in (
            ReportSchedule.objects
            .filter(is_active=True, next_run_at__isnull=True)
            .select_related("organization")
        ):
            schedule.next_run_at = next_report_run(schedule, after=now)
            schedule.save(update_fields=["next_run_at", "updated_at"])

        due_slots = list(
            ReportSchedule.objects
            .filter(is_active=True, next_run_at__lte=now)
            .values_list("id", "next_run_at")
        )

        for schedule_id, scheduled_for in due_slots:
            try:
                schedule = ReportSchedule(pk=schedule_id)
                delivery = send_scheduled_report(
                    schedule,
                    scheduled_for=scheduled_for,
                )
                if delivery is None:
                    continue
                style = (
                    self.style.SUCCESS
                    if delivery.status == delivery.Status.SUCCESS
                    else self.style.ERROR
                )
                self.stdout.write(style(
                    f"Report schedule {schedule_id}: {delivery.status}"
                ))
            except Exception as exc:
                self.stderr.write(
                    self.style.ERROR(
                        f"Report schedule {schedule_id}: {exc}"
                    )
                )
