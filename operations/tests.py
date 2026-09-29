from datetime import time, timedelta

from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from operations.models import Room, Service
from organizations.models import Organization
from scheduling.models import Program, Session


class ServiceLifecycleTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(
            name="مرکز چرخه خدمت",
            slug="service-lifecycle",
            phone="02144444444",
            email="lifecycle@example.com",
            closed_weekdays=[],
        )
        self.user = User.objects.create_user(
            username="lifecycle-admin",
            password="test-password",
            email="lifecycle-admin@example.com",
            mobile="09122222222",
            organization=self.organization,
        )
        permission = Permission.objects.get(
            content_type__app_label="operations",
            codename="change_service",
        )
        self.user.user_permissions.add(permission)
        self.service = Service.objects.create(
            organization=self.organization,
            title="خدمت فعال",
            description="",
            capacity=10,
        )
        self.room = Room.objects.create(
            organization=self.organization,
            title="اتاق ۱",
            capacity=10,
        )
        future = timezone.localtime() + timedelta(days=3)
        self.program = Program.objects.create(
            organization=self.organization,
            service=self.service,
            room=self.room,
            created_by=self.user,
            title="برنامه فعال",
            schedule_type=Program.ScheduleType.RECURRING,
            start_date=future.date(),
            weekdays=[future.weekday()],
            start_time=time(18, 0),
            duration_minutes=60,
            status=Program.Status.ACTIVE,
        )
        self.session = Session.objects.create(
            program=self.program,
            room=self.room,
            starts_at=future,
            ends_at=future + timedelta(hours=1),
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_deactivate_service_closes_registration_and_cancels_future_work(self):
        response = self.client.post(
            reverse("operations:service-deactivate", args=[self.service.id]),
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.service.refresh_from_db()
        self.program.refresh_from_db()
        self.session.refresh_from_db()
        self.assertFalse(self.service.is_active)
        self.assertFalse(self.service.registration_open)
        self.assertEqual(self.program.status, Program.Status.CANCELLED)
        self.assertEqual(self.session.status, Session.Status.CANCELLED)
        self.assertEqual(self.session.cancelled_by_id, self.user.id)
        self.assertGreaterEqual(response.data["cancelled_program_count"], 1)
        self.assertGreaterEqual(response.data["cancelled_session_count"], 1)
