from datetime import datetime

from django.core.management.base import (
    BaseCommand,
)

from django.utils import timezone

from messaging.models import (
    ReportSchedule,
)

from messaging.services.report_sender import (
    send_scheduled_report,
)



class Command(
    BaseCommand
):

    help = (
        "Send scheduled reports"
    )


    def handle(
        self,
        *args,
        **options,
    ):

        now = timezone.localtime()


        schedules = (
            ReportSchedule.objects
            .filter(
                is_active=True,
                send_time__hour=now.hour,
                send_time__minute=now.minute,
            )
            .select_related(
                "organization",
                "target",
            )
        )


        weekday = now.weekday()


        for schedule in schedules:

            if (
                schedule.frequency
                ==
                ReportSchedule
                .Frequency
                .WEEKLY
            ):

                if (
                    schedule.weekday
                    != weekday
                ):
                    continue


            send_scheduled_report(
                schedule
            )


            self.stdout.write(
                self.style.SUCCESS(
                    f"Sent {schedule}"
                )
            )