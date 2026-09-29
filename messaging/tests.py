from datetime import date, datetime, time, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.test import TestCase

from accounts.models import User
from messaging.models import BaleTarget, ReportDelivery, ReportSchedule
from messaging.services.report_schedule import next_report_run
from messaging.services.report_sender import send_scheduled_report
from operations.models import Room, Service
from organizations.models import Organization
from scheduling.models import Program, Session
from messaging.models import Message
from messaging.services.notifications import notify_session_rescheduled


class MessagingReliabilityTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(
            name="Org",
            slug="org",
            phone="02100000000",
            email="org@example.com",
            timezone="Asia/Tehran",
            open_time=time(8, 0),
            close_time=time(21, 0),
            closed_weekdays=[],
        )
        self.user = User.objects.create_user(
            username="operator",
            email="operator@example.com",
            mobile="09120000001",
            password="pass",
            organization=self.organization,
        )
        self.target = BaleTarget.objects.create(
            organization=self.organization,
            title="Main",
            chat_id="12345",
            created_by=self.user,
        )
        self.zone = ZoneInfo(self.organization.timezone)

    def test_weekly_report_uses_python_weekday_mapping(self):
        # 2030-01-05 is Saturday -> Python weekday 5.
        schedule = ReportSchedule(
            organization=self.organization,
            target=self.target,
            title="Weekly",
            report_type=ReportSchedule.ReportType.DAILY,
            frequency=ReportSchedule.Frequency.WEEKLY,
            weekday=5,
            send_time=time(9, 0),
        )
        after = datetime(2030, 1, 4, 12, 0, tzinfo=self.zone)
        result = next_report_run(schedule, after=after).astimezone(self.zone)
        self.assertEqual(result.date(), date(2030, 1, 5))
        self.assertEqual(result.time().replace(tzinfo=None), time(9, 0))

    @patch("messaging.services.report_sender.send_bale_text", return_value=2)
    @patch(
        "messaging.services.report_sender.build_bale_report",
        return_value={"text": "report"},
    )
    def test_scheduled_report_slot_is_sent_once(self, _build, send):
        slot = datetime(2030, 1, 5, 9, 0, tzinfo=self.zone)
        schedule = ReportSchedule.objects.create(
            organization=self.organization,
            target=self.target,
            title="Daily",
            report_type=ReportSchedule.ReportType.DAILY,
            frequency=ReportSchedule.Frequency.DAILY,
            send_time=time(9, 0),
            next_run_at=slot,
            created_by=self.user,
        )

        first = send_scheduled_report(schedule, scheduled_for=slot)
        second = send_scheduled_report(schedule, scheduled_for=slot)

        self.assertEqual(first.id, second.id)
        self.assertEqual(first.status, ReportDelivery.Status.SUCCESS)
        self.assertEqual(first.parts, 2)
        self.assertEqual(send.call_count, 1)
        self.assertEqual(
            ReportDelivery.objects.filter(
                schedule=schedule,
                scheduled_for=slot,
            ).count(),
            1,
        )

    def test_schedule_change_notification_is_deduplicated(self):
        service = Service.objects.create(
            organization=self.organization,
            title="Service",
            description="",
            capacity=10,
        )
        old_room = Room.objects.create(
            organization=self.organization,
            title="Old",
            capacity=10,
        )
        new_room = Room.objects.create(
            organization=self.organization,
            title="New",
            capacity=10,
        )
        program = Program.objects.create(
            organization=self.organization,
            service=service,
            room=new_room,
            created_by=self.user,
            title="Program",
            schedule_type=Program.ScheduleType.ONE_TIME,
            start_date=date(2030, 1, 5),
            weekdays=[],
            start_time=time(12, 0),
            duration_minutes=60,
            status=Program.Status.ACTIVE,
            notify_schedule_changes=True,
        )
        starts = datetime(2030, 1, 5, 12, 0, tzinfo=self.zone)
        session = Session.objects.create(
            program=program,
            room=new_room,
            starts_at=starts,
            ends_at=starts + timedelta(hours=1),
        )
        old_starts = starts - timedelta(hours=1)

        with patch("messaging.services.notifications.dispatch_message"):
            notify_session_rescheduled(
                session=session,
                old_starts_at=old_starts,
                old_room_title=old_room.title,
            )
            notify_session_rescheduled(
                session=session,
                old_starts_at=old_starts,
                old_room_title=old_room.title,
            )

        self.assertEqual(
            Message.objects.filter(
                related_type="program",
                related_id=str(program.id),
                title="تغییر برنامه",
            ).count(),
            1,
        )
