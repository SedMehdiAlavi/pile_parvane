from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from accounts.models import User
from crm.models import FollowUp, Lead, LeadAction, Parent
from crm.services import (
    schedule_primary_lead_follow_up,
    sync_lead_follow_up_summary,
)
from organizations.models import Organization


class LeadFollowUpTests(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(
            name="آزمایش",
            slug="test-org",
            phone="02111111111",
            email="org@example.com",
        )
        self.user = User.objects.create_user(
            username="operator",
            email="operator@example.com",
            mobile="09120000001",
            password="test-pass-123",
            organization=self.organization,
        )
        self.lead = Lead.objects.create(
            organization=self.organization,
            assigned_to=self.user,
            full_name="والد نمونه",
            mobile="09120000002",
            source=Lead.Source.PHONE,
            subject="مشاوره",
            needs=["مشاوره", "دوره"],
            tags=["اولویت بالا", "نیازمند تماس فوری"],
            next_action="تماس برای هماهنگی",
        )

    def test_primary_follow_up_is_created_and_summary_is_synced(self):
        due_at = timezone.now() + timedelta(days=2)

        follow_up = schedule_primary_lead_follow_up(
            lead=self.lead,
            due_at=due_at,
            actor=self.user,
            priority=FollowUp.Priority.HIGH,
        )

        self.lead.refresh_from_db()
        self.assertEqual(FollowUp.objects.count(), 1)
        self.assertEqual(follow_up.lead_id, self.lead.id)
        self.assertTrue(follow_up.is_primary_for_lead)
        self.assertEqual(self.lead.next_follow_up_at, due_at)
        self.assertTrue(
            LeadAction.objects.filter(
                lead=self.lead,
                action_type=LeadAction.Type.FOLLOW_UP_CREATED,
            ).exists()
        )

    def test_rescheduling_primary_follow_up_does_not_duplicate(self):
        first_due = timezone.now() + timedelta(days=1)
        second_due = timezone.now() + timedelta(days=3)
        first = schedule_primary_lead_follow_up(
            lead=self.lead,
            due_at=first_due,
            actor=self.user,
        )
        second = schedule_primary_lead_follow_up(
            lead=self.lead,
            due_at=second_due,
            actor=self.user,
        )

        self.assertEqual(first.id, second.id)
        self.assertEqual(
            FollowUp.objects.filter(
                lead=self.lead,
                status=FollowUp.Status.OPEN,
                is_primary_for_lead=True,
            ).count(),
            1,
        )
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.next_follow_up_at, second_due)

    def test_independent_follow_up_is_allowed(self):
        item = FollowUp(
            organization=self.organization,
            title="پیگیری عمومی",
            due_at=timezone.now() + timedelta(hours=4),
            assigned_to=self.user,
            created_by=self.user,
        )
        item.full_clean()
        item.save()

        self.assertEqual(item.entity_type, "general")
        self.assertIsNone(item.entity_id)
        self.lead.refresh_from_db()
        self.assertIsNone(self.lead.next_follow_up_at)

    def test_summary_uses_earliest_open_follow_up(self):
        later = FollowUp.objects.create(
            organization=self.organization,
            title="بعدی",
            due_at=timezone.now() + timedelta(days=5),
            lead=self.lead,
        )
        earlier = FollowUp.objects.create(
            organization=self.organization,
            title="زودتر",
            due_at=timezone.now() + timedelta(days=1),
            lead=self.lead,
        )

        sync_lead_follow_up_summary(self.lead.id)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.next_follow_up_at, earlier.due_at)

        earlier.status = FollowUp.Status.DONE
        earlier.completed_at = timezone.now()
        earlier.save()
        sync_lead_follow_up_summary(self.lead.id)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.next_follow_up_at, later.due_at)

    def test_follow_up_cannot_point_to_two_entities(self):
        parent = Parent.objects.create(
            organization=self.organization,
            name="والد دوم",
            phone="09120000003",
        )
        item = FollowUp(
            organization=self.organization,
            title="نامعتبر",
            due_at=timezone.now() + timedelta(days=1),
            lead=self.lead,
            parent=parent,
        )

        with self.assertRaises(ValidationError):
            item.full_clean()

    def test_lead_supports_multiple_needs_and_tags(self):
        self.lead.full_clean()
        self.assertEqual(self.lead.needs, ["مشاوره", "دوره"])
        self.assertEqual(
            self.lead.tags,
            ["اولویت بالا", "نیازمند تماس فوری"],
        )


class DirectRegistrationTests(TestCase):
    """A child can be enrolled from the panel without first creating a lead."""

    def setUp(self):
        from datetime import date, time

        from crm.models import Child
        from operations.models import Room, Service
        from scheduling.models import Program

        self.organization = Organization.objects.create(
            name="مجموعه ثبت‌نام", slug="registration-org",
            phone="02122222222", email="registration@example.com",
        )
        self.user = User.objects.create_user(
            username="registrar", email="registrar@example.com",
            mobile="09120000111", password="test-pass-123",
            organization=self.organization,
        )
        self.parent = Parent.objects.create(
            organization=self.organization, name="والد", phone="09120000112",
        )
        self.child = Child.objects.create(
            organization=self.organization, parent=self.parent,
            name="کودک", birth_date=date(2021, 6, 1),
        )
        self.service = Service.objects.create(
            organization=self.organization, title="مادر و کودک",
        )
        self.room = Room.objects.create(
            organization=self.organization, title="اتاق بازی", capacity=12,
        )
        self.program = Program.objects.create(
            organization=self.organization, service=self.service,
            room=self.room, created_by=self.user,
            title="مادر و کودک آبان", schedule_type="one_time",
            start_date=date(2026, 11, 1), start_time=time(17, 0),
            duration_minutes=60, capacity=10, status="active",
        )

    def _serializer(self, program_id=None):
        from types import SimpleNamespace
        from crm.serializers import RegistrationSerializer

        return RegistrationSerializer(
            data={
                "parent_id": self.parent.pk,
                "child_id": self.child.pk,
                "service_id": self.service.pk,
                "program_id": program_id or self.program.pk,
            },
            context={"request": SimpleNamespace(user=self.user)},
        )

    def test_direct_registration_starts_pending_until_financial_confirmation(self):
        from crm.models import Registration, Attendance

        serializer = self._serializer()
        self.assertTrue(serializer.is_valid(), serializer.errors)
        registration = serializer.save()
        self.assertEqual(registration.status, Registration.Status.PENDING_REVIEW)
        self.assertEqual(registration.payment_status, Registration.PaymentStatus.PENDING)
        self.assertEqual(registration.program_id, self.program.pk)
        self.assertEqual(registration.child_id, self.child.pk)
        self.assertEqual(Attendance.objects.count(), 0)

    def test_duplicate_child_in_same_program_is_rejected(self):
        first = self._serializer()
        self.assertTrue(first.is_valid(), first.errors)
        first.save()

        second = self._serializer()
        self.assertFalse(second.is_valid())
        self.assertIn("program_id", second.errors)
