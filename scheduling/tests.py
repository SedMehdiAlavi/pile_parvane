from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.core.exceptions import ValidationError
from django.test import TestCase

from accounts.models import User
from crm.models import Child, Parent, Registration
from operations.models import Instructor, OrganizationInstructor, Room, Service
from organizations.models import Organization
from scheduling.models import (
    CalendarOverride,
    Disruption,
    Program,
    ProgramInstructor,
    ProgramSchedule,
    OfficialHoliday,
    Session,
)
from scheduling.services.calendar_rules import find_calendar_conflicts
from scheduling.services.conflicts import (
    find_child_registration_conflicts,
    find_session_conflicts,
    has_hard_conflicts,
)
from scheduling.services.program_instructor_conflicts import (
    find_instructor_program_conflict,
)
from scheduling.services.program_schedules import validate_schedule_collection
from scheduling.services.session_generation import build_session_candidates
from scheduling.services.disruptions import create_makeup_session
from scheduling.services.smart_scheduling import suggest_session_slots


class SchedulingRegressionTests(TestCase):
    """Regression coverage for hard conflicts and smart slot suggestions."""

    def setUp(self):
        self.organization = Organization.objects.create(
            name="Test Org",
            slug="test-org",
            phone="02100000000",
            email="org@example.com",
            timezone="Asia/Tehran",
            open_time=time(8, 0),
            close_time=time(20, 0),
            closed_weekdays=[],
        )
        self.user = User.objects.create_user(
            username="operator",
            email="operator@example.com",
            mobile="09120000000",
            password="test-pass",
            organization=self.organization,
        )
        self.service = Service.objects.create(
            organization=self.organization,
            title="Service",
        )
        self.room_a = Room.objects.create(
            organization=self.organization,
            title="A",
            capacity=20,
        )
        self.room_b = Room.objects.create(
            organization=self.organization,
            title="B",
            capacity=20,
        )
        self.zone = ZoneInfo(self.organization.timezone)

    def _program(self, *, title, room, start_date=None, start_time=time(10, 0)):
        start_date = start_date or date(2030, 1, 7)
        return Program.objects.create(
            organization=self.organization,
            service=self.service,
            room=room,
            created_by=self.user,
            title=title,
            schedule_type=Program.ScheduleType.ONE_TIME,
            start_date=start_date,
            weekdays=[],
            start_time=start_time,
            duration_minutes=60,
            capacity=10,
            status=Program.Status.ACTIVE,
        )

    def _dt(self, year=2030, month=1, day=7, hour=10, minute=0):
        return datetime(year, month, day, hour, minute, tzinfo=self.zone)



    def test_official_holiday_is_calendar_conflict(self):
        OfficialHoliday.objects.create(
            date=date(2030, 1, 7),
            jalali_year=1408,
            title="تعطیل رسمی آزمایشی",
        )

        conflicts = find_calendar_conflicts(
            organization=self.organization,
            starts_at=self._dt(),
            ends_at=self._dt() + timedelta(hours=1),
        )

        self.assertTrue(
            any(item.get("source") == "official_holiday" for item in conflicts)
        )

    def test_explicit_open_override_can_open_official_holiday(self):
        OfficialHoliday.objects.create(
            date=date(2030, 1, 7),
            jalali_year=1408,
            title="تعطیل رسمی آزمایشی",
        )
        CalendarOverride.objects.create(
            organization=self.organization,
            date=date(2030, 1, 7),
            status=CalendarOverride.Status.OPEN,
            created_by=self.user,
        )

        conflicts = find_calendar_conflicts(
            organization=self.organization,
            starts_at=self._dt(),
            ends_at=self._dt() + timedelta(hours=1),
        )

        self.assertFalse(
            any(item.get("source") == "official_holiday" for item in conflicts)
        )

    def test_draft_program_instructor_overlap_is_detected_before_activation(self):
        instructor = Instructor.objects.create(
            full_name="Overlap Instructor",
            mobile="09121111111",
        )
        OrganizationInstructor.objects.create(
            organization=self.organization,
            instructor=instructor,
            is_active=True,
        )

        first = Program.objects.create(
            organization=self.organization,
            service=self.service,
            room=self.room_a,
            created_by=self.user,
            title="First draft",
            schedule_type=Program.ScheduleType.ONE_TIME,
            start_date=date(2030, 1, 7),
            weekdays=[],
            start_time=time(10, 0),
            duration_minutes=60,
            capacity=10,
            status=Program.Status.DRAFT,
        )
        ProgramInstructor.objects.create(
            program=first,
            instructor=instructor,
            role=ProgramInstructor.Role.PRIMARY,
            assigned_by=self.user,
        )

        second = Program.objects.create(
            organization=self.organization,
            service=self.service,
            room=self.room_b,
            created_by=self.user,
            title="Second draft",
            schedule_type=Program.ScheduleType.ONE_TIME,
            start_date=date(2030, 1, 7),
            weekdays=[],
            start_time=time(10, 30),
            duration_minutes=60,
            capacity=10,
            status=Program.Status.DRAFT,
        )

        conflict = find_instructor_program_conflict(
            program=second,
            instructor_id=instructor.id,
        )

        self.assertIsNotNone(conflict)
        self.assertEqual(conflict["program_id"], first.id)
        self.assertEqual(conflict["program_title"], "First draft")

    def test_cancelled_regular_session_can_get_makeup_without_disruption_state(self):
        program = self._program(
            title="Makeup source",
            room=self.room_a,
            start_date=date(2030, 1, 7),
            start_time=time(10, 0),
        )
        original = Session.objects.create(
            program=program,
            room=self.room_a,
            starts_at=self._dt(),
            ends_at=self._dt() + timedelta(hours=1),
            status=Session.Status.CANCELLED,
            session_type=Session.SessionType.REGULAR,
            makeup_status=Session.MakeupStatus.NOT_REQUIRED,
        )

        makeup = create_makeup_session(
            original_session_id=original.id,
            room_id=self.room_b.id,
            starts_at=self._dt(day=8),
            ends_at=self._dt(day=8) + timedelta(hours=1),
            actor=self.user,
        )

        original.refresh_from_db()
        self.assertEqual(makeup.session_type, Session.SessionType.MAKEUP)
        self.assertEqual(makeup.original_session_id, original.id)
        self.assertEqual(original.makeup_status, Session.MakeupStatus.SCHEDULED)

    def test_one_time_program_builds_exactly_one_session(self):
        program = self._program(
            title="One time",
            room=self.room_a,
            start_date=date(2030, 1, 7),
            start_time=time(10, 0),
        )

        candidates = build_session_candidates(program)

        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["starts_at"], self._dt())
        self.assertEqual(
            candidates[0]["ends_at"],
            self._dt() + timedelta(hours=1),
        )

    def test_recurring_program_merges_multiple_schedules_chronologically(self):
        program = Program.objects.create(
            organization=self.organization,
            service=self.service,
            room=self.room_a,
            created_by=self.user,
            title="Multi shift",
            schedule_type=Program.ScheduleType.RECURRING,
            repeat_mode=Program.RepeatMode.COUNT,
            session_count=4,
            start_date=date(2030, 1, 7),
            weekdays=[0],
            start_time=time(10, 0),
            duration_minutes=60,
            capacity=10,
            status=Program.Status.DRAFT,
        )
        ProgramSchedule.objects.create(
            program=program,
            weekdays=[0],
            start_time=time(10, 0),
            duration_minutes=60,
            position=0,
        )
        ProgramSchedule.objects.create(
            program=program,
            weekdays=[0],
            start_time=time(15, 0),
            duration_minutes=90,
            position=1,
        )

        candidates = build_session_candidates(program)

        self.assertEqual(len(candidates), 4)
        self.assertEqual(
            [candidate["starts_at"] for candidate in candidates],
            [
                self._dt(hour=10),
                self._dt(hour=15),
                self._dt(day=14, hour=10),
                self._dt(day=14, hour=15),
            ],
        )
        self.assertEqual(
            [candidate["schedule_title"] for candidate in candidates],
            ["سانس 1", "سانس 2", "سانس 1", "سانس 2"],
        )
        self.assertEqual(
            candidates[1]["ends_at"],
            self._dt(hour=15) + timedelta(minutes=90),
        )

    def test_program_schedules_reject_overlapping_times_on_same_day(self):
        program = Program.objects.create(
            organization=self.organization,
            service=self.service,
            room=self.room_a,
            created_by=self.user,
            title="Overlap",
            schedule_type=Program.ScheduleType.RECURRING,
            repeat_mode=Program.RepeatMode.COUNT,
            session_count=4,
            start_date=date(2030, 1, 7),
            weekdays=[0],
            start_time=time(10, 0),
            duration_minutes=60,
            capacity=10,
            status=Program.Status.DRAFT,
        )

        with self.assertRaises(ValidationError):
            validate_schedule_collection(
                program=program,
                schedules_data=[
                    {
                        "title": "اول",
                        "weekdays": [0],
                        "start_time": time(10, 0),
                        "duration_minutes": 60,
                    },
                    {
                        "title": "دوم",
                        "weekdays": [0],
                        "start_time": time(10, 30),
                        "duration_minutes": 60,
                    },
                ],
            )

    def test_active_disruption_keeps_cancelled_session_room_blocked(self):
        program = self._program(title="Original", room=self.room_a)
        starts_at = self._dt()
        ends_at = starts_at + timedelta(hours=1)
        cancelled = Session.objects.create(
            program=program,
            room=self.room_a,
            starts_at=starts_at,
            ends_at=ends_at,
            status=Session.Status.CANCELLED,
        )
        disruption = Disruption.objects.create(
            organization=self.organization,
            disruption_type=Disruption.Type.EMERGENCY,
            scope=Disruption.Scope.SESSION,
            starts_at=starts_at,
            ends_at=ends_at,
            reason="Room unavailable",
            status=Disruption.Status.ACTIVE,
            created_by=self.user,
        )
        cancelled.disruption = disruption
        cancelled.save(update_fields=["disruption", "updated_at"])

        conflicts = find_session_conflicts(
            organization_id=self.organization.id,
            room=self.room_a,
            starts_at=starts_at,
            ends_at=ends_at,
            instructor_ids=set(),
        )

        disruption_conflicts = [
            item for item in conflicts if item.get("source") == "disruption"
        ]
        self.assertTrue(disruption_conflicts)
        self.assertTrue(has_hard_conflicts(disruption_conflicts))
        self.assertTrue(
            any(
                item["type"] == "room"
                and item["resource_id"] == self.room_a.id
                and item["overridable"] is False
                for item in disruption_conflicts
            )
        )

    def test_confirmed_child_overlap_is_a_non_overridable_conflict(self):
        program_a = self._program(title="Program A", room=self.room_a)
        program_b = self._program(title="Program B", room=self.room_b)
        starts_at = self._dt()
        ends_at = starts_at + timedelta(hours=1)
        session_a = Session.objects.create(
            program=program_a,
            room=self.room_a,
            starts_at=starts_at,
            ends_at=ends_at,
        )
        session_b = Session.objects.create(
            program=program_b,
            room=self.room_b,
            starts_at=starts_at + timedelta(minutes=15),
            ends_at=ends_at + timedelta(minutes=15),
        )
        parent = Parent.objects.create(
            organization=self.organization,
            name="Parent",
            phone="09121111111",
        )
        child = Child.objects.create(
            organization=self.organization,
            parent=parent,
            name="Child",
            birth_date=date(2025, 1, 1),
        )
        for program in (program_a, program_b):
            Registration.objects.create(
                organization=self.organization,
                parent=parent,
                child=child,
                service=self.service,
                program=program,
                status=Registration.Status.CONFIRMED,
                payment_status=Registration.PaymentStatus.CONFIRMED,
                created_by=self.user,
            )

        conflicts = find_session_conflicts(
            organization_id=self.organization.id,
            room=self.room_a,
            starts_at=starts_at,
            ends_at=ends_at,
            instructor_ids=set(),
            exclude_session_id=session_a.id,
            program_id=program_a.id,
        )

        child_conflicts = [item for item in conflicts if item["type"] == "child"]
        self.assertEqual(len(child_conflicts), 1)
        self.assertEqual(child_conflicts[0]["resource_id"], child.id)
        self.assertEqual(child_conflicts[0]["conflicting_session_id"], session_b.id)
        self.assertIs(child_conflicts[0]["overridable"], False)
        self.assertTrue(has_hard_conflicts(child_conflicts))

        registration_conflicts = find_child_registration_conflicts(
            child_id=child.id,
            program=program_a,
        )
        self.assertTrue(registration_conflicts)
        self.assertTrue(has_hard_conflicts(registration_conflicts))

    def test_time_range_disruption_blocks_only_selected_room(self):
        starts_at = self._dt()
        ends_at = starts_at + timedelta(hours=1)
        disruption = Disruption.objects.create(
            organization=self.organization,
            disruption_type=Disruption.Type.EMERGENCY,
            scope=Disruption.Scope.TIME_RANGE,
            starts_at=starts_at,
            ends_at=ends_at,
            reason="Only room A is unavailable",
            status=Disruption.Status.ACTIVE,
            created_by=self.user,
        )
        disruption.rooms.add(self.room_a)

        blocked = find_session_conflicts(
            organization_id=self.organization.id,
            room=self.room_a,
            starts_at=starts_at,
            ends_at=ends_at,
            instructor_ids=set(),
        )
        free = find_session_conflicts(
            organization_id=self.organization.id,
            room=self.room_b,
            starts_at=starts_at,
            ends_at=ends_at,
            instructor_ids=set(),
        )

        self.assertTrue(any(item.get("source") == "disruption" for item in blocked))
        self.assertFalse(any(item.get("source") == "disruption" for item in free))

    def test_smart_reschedule_skips_current_slot_and_blocked_slots(self):
        # A Monday keeps this fixture independent of default weekly closures.
        program = self._program(
            title="Smart",
            room=self.room_a,
            start_date=date(2030, 1, 7),
            start_time=time(10, 0),
        )
        starts_at = self._dt()
        session = Session.objects.create(
            program=program,
            room=self.room_a,
            starts_at=starts_at,
            ends_at=starts_at + timedelta(hours=1),
        )
        disruption = Disruption.objects.create(
            organization=self.organization,
            disruption_type=Disruption.Type.EMERGENCY,
            scope=Disruption.Scope.TIME_RANGE,
            starts_at=starts_at + timedelta(hours=1),
            ends_at=starts_at + timedelta(hours=2),
            reason="Blocked next slot",
            status=Disruption.Status.ACTIVE,
            created_by=self.user,
        )
        disruption.rooms.add(self.room_a, self.room_b)

        suggestions = suggest_session_slots(
            session=session,
            for_makeup=False,
            days_ahead=1,
            max_results=10,
            interval_minutes=30,
            from_datetime=starts_at,
        )

        self.assertTrue(suggestions)
        self.assertFalse(
            any(
                item["room"]["id"] == self.room_a.id
                and item["starts_at"] == starts_at
                for item in suggestions
            )
        )
        self.assertFalse(
            any(
                starts_at + timedelta(hours=1) <= item["starts_at"]
                < starts_at + timedelta(hours=2)
                for item in suggestions
            )
        )
        for item in suggestions:
            self.assertFalse(
                find_session_conflicts(
                    organization_id=self.organization.id,
                    room=Room.objects.get(pk=item["room"]["id"]),
                    starts_at=item["starts_at"],
                    ends_at=item["ends_at"],
                    instructor_ids=set(),
                    exclude_session_id=session.id,
                    program_id=program.id,
                )
            )
