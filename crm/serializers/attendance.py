from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)
from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from crm.models import Attendance
from crm.serializers.summary import ChildSummarySerializer
from scheduling.models import Session


class AttendanceSerializer(serializers.ModelSerializer):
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

    session_status = serializers.CharField(
        source="session.status",
        read_only=True,
    )

    session_status_display = serializers.CharField(
        source="session.get_status_display",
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
            "session_status",
            "session_status_display",
            "starts_at",
            "ends_at",
            "status",
            "status_display",
            "note",
            "recorded_by",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields


class AttendanceUpdateSerializer(
    serializers.ModelSerializer
):
    class Meta:
        model = Attendance

        fields = (
            "status",
            "note",
        )

    def validate(self, attrs):
        if (
            self.instance
            and self.instance.session.status
            == Session.Status.CANCELLED
        ):
            raise serializers.ValidationError(
                "برای جلسه لغوشده نمی‌توان حضور و غیاب ثبت کرد."
            )

        return attrs

    def update(
        self,
        instance,
        validated_data,
    ):
        instance.status = validated_data.get(
            "status",
            instance.status,
        )

        instance.note = validated_data.get(
            "note",
            instance.note,
        )

        instance.recorded_by = (
            self.context["request"].user
        )

        try:
            instance.full_clean()

        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc

        instance.save()

        return instance