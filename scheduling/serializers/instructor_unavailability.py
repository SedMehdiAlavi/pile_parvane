from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)
from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from operations.models import Instructor
from operations.serializers import InstructorSummarySerializer
from organizations.models import Organization
from organizations.serializers import (
    OrganizationSummarySerializer,
)
from scheduling.models import InstructorUnavailability


class InstructorUnavailabilitySerializer(
    serializers.ModelSerializer
):
    organization = OrganizationSummarySerializer(
        read_only=True,
    )

    organization_id = serializers.PrimaryKeyRelatedField(
        source="organization",
        queryset=Organization.objects.filter(
            is_active=True,
        ),
        write_only=True,
        required=False,
    )

    instructor = InstructorSummarySerializer(
        read_only=True,
    )

    instructor_id = serializers.PrimaryKeyRelatedField(
        source="instructor",
        queryset=Instructor.objects.filter(
            is_active=True,
        ),
        write_only=True,
    )

    created_by = UserSummarySerializer(
        read_only=True,
    )

    repeat_mode_display = serializers.CharField(
        source="get_repeat_mode_display",
        read_only=True,
    )

    weekday_display = serializers.CharField(
        source="get_weekday_display",
        read_only=True,
    )

    class Meta:
        model = InstructorUnavailability

        fields = (
            "id",
            "organization",
            "organization_id",
            "instructor",
            "instructor_id",
            "date",
            "start_time",
            "end_time",
            "repeat_mode",
            "repeat_mode_display",
            "weekday",
            "weekday_display",
            "note",
            "created_by",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "created_by",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        actor = self.context[
            "request"
        ].user

        organization = attrs.get(
            "organization",
            getattr(
                self.instance,
                "organization",
                None,
            ),
        )

        if self.instance is None:
            if actor.is_superuser:
                if organization is None:
                    raise serializers.ValidationError({
                        "organization_id":
                            "انتخاب مجموعه الزامی است."
                    })
            else:
                organization = actor.organization
                attrs["organization"] = organization

        elif (
            "organization" in attrs
            and organization
            != self.instance.organization
        ):
            raise serializers.ValidationError({
                "organization_id":
                    "مجموعه محدودیت قابل تغییر نیست."
            })

        instructor = attrs.get(
            "instructor",
            getattr(
                self.instance,
                "instructor",
                None,
            ),
        )

        if (
            instructor
            and organization
            and not instructor.organization_memberships.filter(
                organization=organization,
                is_active=True,
            ).exists()
        ):
            raise serializers.ValidationError({
                "instructor_id":
                    "این مربی همکاری فعالی با مجموعه ندارد."
            })

        repeat_mode = attrs.get(
            "repeat_mode",
            getattr(
                self.instance,
                "repeat_mode",
                InstructorUnavailability.RepeatMode.ONCE,
            ),
        )

        weekday = attrs.get(
            "weekday",
            getattr(
                self.instance,
                "weekday",
                None,
            ),
        )

        if repeat_mode == InstructorUnavailability.RepeatMode.ONCE:
            attrs["weekday"] = None
        elif weekday is None:
            raise serializers.ValidationError({
                "weekday": (
                    "برای محدودیت تا پایان ماه یا سال، انتخاب روز هفته الزامی است."
                )
            })

        return attrs

    def create(self, validated_data):
        validated_data["created_by"] = (
            self.context["request"].user
        )

        instance = InstructorUnavailability(
            **validated_data
        )

        try:
            instance.full_clean()

        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc

        instance.save()

        return instance

    def update(
        self,
        instance,
        validated_data,
    ):
        for field, value in validated_data.items():
            setattr(
                instance,
                field,
                value,
            )

        try:
            instance.full_clean()

        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc

        instance.save()

        return instance