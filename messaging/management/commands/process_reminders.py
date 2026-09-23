from django.core.management.base import BaseCommand

from messaging.services.notifications import (
    process_followup_reminders,
    process_session_reminders,
)


class Command(BaseCommand):
    help = "ارسال یادآوری جلسات و پیگیری‌ها"

    def handle(self, *args, **options):
        followups = process_followup_reminders()
        sessions = process_session_reminders()
        self.stdout.write(
            self.style.SUCCESS(
                f"Reminders processed: followups={followups}, sessions={sessions}"
            )
        )
