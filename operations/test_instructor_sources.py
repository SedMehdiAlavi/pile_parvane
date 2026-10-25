from datetime import date, time

from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from accounts.models import User
from operations.models import Instructor, OrganizationInstructor, Room, Service
from organizations.models import Organization
from scheduling.models import Program, ProgramInstructor, InstructorUnavailability


class InstructorSourceTests(TestCase):
    def setUp(self):
        self.org = Organization.objects.create(
            name="Center A", slug="instructor-sources-a", phone="02144444444",
            email="inst-a@example.com", closed_weekdays=[],
        )
        self.other_org = Organization.objects.create(
            name="Center B", slug="instructor-sources-b", phone="02155555555",
            email="inst-b@example.com", closed_weekdays=[],
        )
        self.manager = User.objects.create_user(
            username="manager-instructors", email="inst-manager@example.com",
            mobile="09123111111", password="pass", organization=self.org,
        )
        self.staff = User.objects.create_user(
            username="staff-instructors", email="inst-staff@example.com",
            mobile="09123222222", password="pass", organization=self.org,
            first_name="مریم", last_name="احمدی",
        )
        self.other_staff = User.objects.create_user(
            username="staff-outside", email="inst-other@example.com",
            mobile="09123333333", password="pass", organization=self.other_org,
        )
        for codename in (
            "add_instructor", "view_instructor", "change_instructor",
            "add_organizationinstructor",
        ):
            self.manager.user_permissions.add(
                Permission.objects.get(codename=codename, content_type__app_label="operations")
            )
        self.client = APIClient()
        self.client.force_authenticate(self.manager)
        self.url = reverse("operations:instructor-list")

    def test_external_instructor_needs_no_user_mobile_or_membership(self):
        response = self.client.post(self.url, {
            "source_type": "external", "full_name": "ناهید رضایی",
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        instructor = Instructor.objects.get(pk=response.data["id"])
        self.assertIsNone(instructor.user_id)
        self.assertIsNone(instructor.mobile)
        self.assertEqual(instructor.external_organization_id, self.org.pk)
        self.assertFalse(OrganizationInstructor.objects.filter(instructor=instructor).exists())
        self.assertTrue(instructor.is_available_for_organization(self.org.pk))
        self.assertFalse(instructor.is_available_for_organization(self.other_org.pk))
        listing = self.client.get(self.url).data
        rows = listing.get("results", listing) if isinstance(listing, dict) else listing
        self.assertEqual(rows[0]["id"], instructor.pk)

    def test_registered_instructor_must_be_member_of_selected_org(self):
        response = self.client.post(self.url, {
            "source_type": "user", "user_id": self.staff.id,
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        instructor = Instructor.objects.get(pk=response.data["id"])
        self.assertEqual(instructor.user_id, self.staff.pk)
        self.assertEqual(instructor.full_name, "مریم احمدی")
        self.assertTrue(OrganizationInstructor.objects.filter(
            instructor=instructor, organization=self.org, is_active=True
        ).exists())
        duplicate = self.client.post(self.url, {
            "source_type": "user", "user_id": self.staff.pk,
        }, format="json")
        self.assertEqual(duplicate.status_code, 400)

    def test_cross_center_user_cannot_be_selected(self):
        response = self.client.post(self.url, {
            "source_type": "user", "user_id": self.other_staff.pk,
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Instructor.objects.filter(user=self.other_staff).exists())
        eligible = self.client.get(f"{self.url}eligible-users/")
        self.assertEqual(eligible.status_code, 200)
        self.assertNotIn(self.other_staff.pk, [value["id"] for value in eligible.data])

    def test_external_instructor_can_be_assigned_but_not_to_other_org(self):
        instructor = Instructor.objects.create(full_name="لیلا مرادی", external_organization=self.org)
        service = Service.objects.create(organization=self.org, title="کودک و مادر")
        room = Room.objects.create(organization=self.org, title="کارگاه", capacity=9)
        program = Program.objects.create(
            organization=self.org, service=service, room=room,
            created_by=self.manager, title="کلاس", schedule_type=Program.ScheduleType.ONE_TIME,
            start_date=date(2031, 6, 9), start_time=time(17, 0),
            duration_minutes=60, weekdays=[], capacity=9,
        )
        ProgramInstructor(program=program, instructor=instructor,
                          role=ProgramInstructor.Role.PRIMARY).full_clean()
        from scheduling.models import InstructorUnavailability
        InstructorUnavailability(
            organization=self.org, instructor=instructor, date=date(2031, 6, 9),
            start_time=time(13, 0), end_time=time(15, 0),
        ).full_clean()
        other_service = Service.objects.create(organization=self.other_org, title="خدمت دیگر")
        other_room = Room.objects.create(organization=self.other_org, title="اتاق دیگر", capacity=9)
        other_program = Program.objects.create(
            organization=self.other_org, service=other_service, room=other_room,
            created_by=self.other_staff, title="برنامه دوم",
            schedule_type=Program.ScheduleType.ONE_TIME, start_date=date(2031, 6, 9),
            start_time=time(17, 0), duration_minutes=60, weekdays=[], capacity=9,
        )
        with self.assertRaises(ValidationError):
            ProgramInstructor(program=other_program, instructor=instructor,
                              role=ProgramInstructor.Role.PRIMARY).full_clean()

    def test_legacy_instructor_with_membership_remains_usable(self):
        legacy = Instructor.objects.create(full_name="مربی قدیمی", mobile="09123444444")
        OrganizationInstructor.objects.create(organization=self.org, instructor=legacy)
        self.assertTrue(legacy.is_available_for_organization(self.org.pk))
        result = self.client.get(reverse("operations:instructor-detail", args=[legacy.pk]))
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data["source_type"], "legacy")
