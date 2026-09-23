from django.core.management.base import (
    BaseCommand,
)
from django.utils import timezone

from messaging.models import Message
from messaging.services import (
    dispatch_message,
    process_followup_reminders,
    process_session_reminders,
)


class Command(BaseCommand):
    help = (
        "ارسال پیام‌های زمان‌بندی‌شده"
    )

    def handle(
        self,
        *args,
        **options,
    ):
        now = timezone.now()

        ids = list(
            Message.objects
            .filter(
                status=(
                    Message.Status.SCHEDULED
                ),
                next_run_at__lte=now,
            )
            .values_list(
                "id",
                flat=True,
            )
        )


        for message_id in ids:
            try:
                dispatch_message(
                    message_id
                )

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Message {message_id} processed."
                    )
                )

            except Exception as exc:
                self.stderr.write(
                    self.style.ERROR(
                        f"Message {message_id}: {exc}"
                    )
                )

        try:
            followups = process_followup_reminders(now=now)
            sessions = process_session_reminders(now=now)
            self.stdout.write(
                self.style.SUCCESS(
                    f"Reminders: followups={followups}, sessions={sessions}"
                )
            )
        except Exception as exc:
            self.stderr.write(
                self.style.ERROR(f"Reminders: {exc}")
            )
