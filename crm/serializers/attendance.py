from rest_framework import serializers

from accounts.serializers import (
    UserSummarySerializer,
)
from crm.models import Attendance
from crm.serializers.summary import (
    ChildSummarySerializer,
)


class AttendanceSerializer(
    serializers.ModelSerializer
):
    child = ChildSummarySerializer(
        read_only=True,
    )

    recorded_by = UserSummarySerializer(
        read_only=True,
    )

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    program_title = serializers.CharField(
        source="program.title",
        read_only=True,
    )

    starts_at = serializers.DateTimeField(
        source="session.starts_at",
        read_only=True,
    )

    ends_at = serializers.DateTimeField(
        source="session.ends_at",
        read_only=True,
    )

    class Meta:
        model = Attendance

        fields = (
            "id",
            "registration_id",
            "child",
            "program_id",
            "program_title",
            "session_id",
            "starts_at",
            "ends_at",
            "status",
            "status_display",
            "note",
            "recorded_by",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "registration_id",
            "child",
            "program_id",
            "program_title",
            "session_id",
            "starts_at",
            "ends_at",
            "recorded_by",
            "created_at",
            "updated_at",
        )


class AttendanceUpdateSerializer(
    serializers.ModelSerializer
):
    class Meta:
        model = Attendance

        fields = (
            "status",
            "note",
        )