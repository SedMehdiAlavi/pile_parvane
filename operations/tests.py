from django.test import TestCase

# Create your tests here.

from datetime import timedelta, time

from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from operations.models import ProgramType, Room, Service
from organizations.models import Organization
from scheduling.models import Program, Session


class ProgramTypeManagementTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(
            name="مرکز تست عملیات",
            slug="operations-test",
            phone="02133333333",
            email="operations@example.com",
        )
        self.user = User.objects.create_user(
            username="operations-admin",
            password="test-password",
            email="operations-admin@example.com",
            mobile="09121111111",
            organization=self.organization,
        )
        permissions = Permission.objects.filter(
            content_type__app_label="operations",
            codename__in=[
                "view_programtype",
                "add_programtype",
                "change_programtype",
                "delete_programtype",
            ],
        )
        self.user.user_permissions.add(*permissions)
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.url = reverse("operations:program-type-list")

    def test_create_program_type_is_scoped_to_actor_organization(self):
        response = self.client.post(self.url, {"name": "ارزیابی"}, format="json")
        self.assertEqual(response.status_code, 201)
        row = ProgramType.objects.get(pk=response.data["id"])
        self.assertEqual(row.organization_id, self.organization.id)

    def test_delete_used_program_type_archives_instead_of_deleting(self):
        row = ProgramType.objects.create(
            organization=self.organization,
            name="کلاس",
            created_by=self.user,
        )
        Service.objects.create(
            organization=self.organization,
            title="خدمت تست",
            description="",
            capacity=10,
            program_type=row,
        )
        response = self.client.delete(
            reverse("operations:program-type-detail", args=[row.id])
        )
        self.assertEqual(response.status_code, 200)
        row.refresh_from_db()
        self.assertFalse(row.is_active)
        self.assertIsNotNone(row.archived_at)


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
            program_type=Program.ProgramType.RECURRING,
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
