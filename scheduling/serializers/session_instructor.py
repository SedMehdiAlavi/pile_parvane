from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from operations.models import Instructor
from operations.serializers import InstructorSummarySerializer
from scheduling.models import SessionInstructor


class SessionInstructorSerializer(
    serializers.ModelSerializer
):
    instructor = InstructorSummarySerializer(
        read_only=True,
    )

    assigned_by = UserSummarySerializer(read_only=True)

    role_display = serializers.CharField(
        source="get_role_display",
        read_only=True,
    )

    class Meta:
        model = SessionInstructor
        fields = (
            "id",
            "instructor",
            "assigned_by",
            "role",
            "role_display",
            "assigned_at",
            "notes",
            "created_at",
            "updated_at",
        )


class ConflictOverrideSerializerMixin(
    serializers.Serializer
):
    allow_override = serializers.BooleanField(
        default=False,
    )

    override_reason = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )

    def validate(self, attrs):
        attrs = super().validate(attrs)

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


class SessionInstructorCreateSerializer(
    ConflictOverrideSerializerMixin
):
    instructor_id = serializers.PrimaryKeyRelatedField(
        source="instructor",
        queryset=Instructor.objects.filter(is_active=True),
    )

    role = serializers.ChoiceField(
        choices=SessionInstructor.Role.choices,
        default=SessionInstructor.Role.ASSISTANT,
    )

    notes = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )


class SessionInstructorUpdateSerializer(
    serializers.Serializer
):
    role = serializers.ChoiceField(
        choices=SessionInstructor.Role.choices,
        required=False,
    )

    notes = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError({
                "detail": "حداقل یک فیلد باید ارسال شود."
            })

        return attrs


class SessionInstructorReplaceSerializer(
    ConflictOverrideSerializerMixin
):
    new_instructor_id = (
        serializers.PrimaryKeyRelatedField(
            source="new_instructor",
            queryset=Instructor.objects.filter(
                is_active=True
            ),
        )
    )

    notes = serializers.CharField(
        required=False,
        allow_blank=True,
    )