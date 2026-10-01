from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from operations.models import Room
from operations.serializers import (
    RoomSummarySerializer,
    ServiceSummarySerializer,
)
from scheduling.models import Session
from scheduling.serializers.summary import (
    ProgramSummarySerializer,
)


class SessionSerializer(serializers.ModelSerializer):
    program = ProgramSummarySerializer(read_only=True)
    service = ServiceSummarySerializer(
        source="program.service",
        read_only=True,
    )
    room = RoomSummarySerializer(read_only=True)
    instructors = serializers.SerializerMethodField()
    session_number = serializers.SerializerMethodField()
    session_total = serializers.SerializerMethodField()
    organization_id = serializers.IntegerField(
        source="program.organization_id",
        read_only=True,
    )
    override_by = UserSummarySerializer(read_only=True)

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    cancelled_by = UserSummarySerializer(
        read_only=True,
    )
    
    session_type_display = serializers.CharField(
        source="get_session_type_display",
        read_only=True,
    )

    makeup_status_display = serializers.CharField(
        source="get_makeup_status_display",
        read_only=True,
    )

    original_session_id = serializers.IntegerField(
        read_only=True,
    )

    disruption_id = serializers.IntegerField(
        read_only=True,
    )

    class Meta:
        model = Session
        fields = (
            "id",
            "program",
            "service",
            "room",
            "instructors",
            "session_number",
            "session_total",
            "organization_id",
            "starts_at",
            "ends_at",
            "status",
            "status_display",
            "session_type",
            "session_type_display",
            "original_session_id",
            "disruption_id",
            "makeup_status",
            "makeup_status_display",
            "cancelled_at",
            "cancelled_by",
            "cancellation_reason",
            "is_conflict_overridden",
            "override_by",
            "override_reason",
            "overridden_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_instructors(self, session):
        request = self.context.get("request")
        user = getattr(request, "user", None)

        if (
            user is None
            or not user.is_authenticated
            or not (
                user.is_superuser
                or user.has_perm(
                    "scheduling.view_sessioninstructor"
                )
            )
        ):
            return None

        role_order = {
            "primary": 0,
            "assistant": 1,
            "substitute": 2,
            "guest": 3,
        }

        assignments = list(
            session.instructor_assignments.all()
        )
        assignments.sort(
            key=lambda item: (
                role_order.get(item.role, 99),
                item.instructor.full_name,
            )
        )

        return [
            {
                "id": assignment.instructor_id,
                "assignment_id": assignment.id,
                "full_name": assignment.instructor.full_name,
                "role": assignment.role,
                "role_display": assignment.get_role_display(),
            }
            for assignment in assignments
        ]

    def _ensure_session_sequence_cache(self, session):
        if hasattr(self, "_session_sequence_cache"):
            return

        parent_instance = getattr(
            getattr(self, "parent", None),
            "instance",
            None,
        )

        if parent_instance is None:
            program_ids = {session.program_id}
        else:
            try:
                program_ids = {
                    item.program_id
                    for item in parent_instance
                }
            except TypeError:
                program_ids = {session.program_id}

        rows = (
            Session.objects
            .filter(
                program_id__in=program_ids,
                session_type=Session.SessionType.REGULAR,
            )
            .order_by("program_id", "starts_at", "id")
            .values_list("id", "program_id")
        )

        number_by_session = {}
        total_by_program = {}
        current_program = None
        number = 0

        for session_id, program_id in rows:
            if program_id != current_program:
                current_program = program_id
                number = 0

            number += 1
            number_by_session[session_id] = number
            total_by_program[program_id] = number

        self._session_sequence_cache = (
            number_by_session,
            total_by_program,
        )

    def get_session_number(self, session):
        self._ensure_session_sequence_cache(session)
        number_by_session, _ = self._session_sequence_cache

        source_id = (
            session.original_session_id
            if session.session_type == Session.SessionType.MAKEUP
            and session.original_session_id
            else session.id
        )

        return number_by_session.get(source_id)

    def get_session_total(self, session):
        self._ensure_session_sequence_cache(session)
        _, total_by_program = self._session_sequence_cache
        return total_by_program.get(session.program_id, 0)


class SessionRescheduleSerializer(
    serializers.Serializer
):
    room_id = serializers.PrimaryKeyRelatedField(
        source="room",
        queryset=Room.objects.filter(is_active=True),
        required=False,
    )

    starts_at = serializers.DateTimeField(
        required=False,
    )

    ends_at = serializers.DateTimeField(
        required=False,
    )

    allow_override = serializers.BooleanField(
        default=False,
    )

    override_reason = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )

    def validate(self, attrs):
        session = self.context["session"]

        if not any(
            field in attrs
            for field in ("room", "starts_at", "ends_at")
        ):
            raise serializers.ValidationError({
                "detail": (
                    "حداقل یکی از زمان شروع، زمان پایان "
                    "یا اتاق باید تغییر کند."
                )
            })

        room = attrs.get("room", session.room)
        starts_at = attrs.get(
            "starts_at",
            session.starts_at,
        )
        ends_at = attrs.get(
            "ends_at",
            session.ends_at,
        )

        if room.organization_id != (
            session.program.organization_id
        ):
            raise serializers.ValidationError({
                "room_id": (
                    "اتاق باید متعلق به مجموعهٔ جلسه باشد."
                )
            })

        if ends_at <= starts_at:
            raise serializers.ValidationError({
                "ends_at": (
                    "زمان پایان باید بعد از زمان شروع باشد."
                )
            })

        if (
            attrs["allow_override"]
            and not attrs["override_reason"].strip()
        ):
            raise serializers.ValidationError({
                "override_reason": (
                    "در حالت Override ثبت دلیل الزامی است."
                )
            })

        return attrs