from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)
from rest_framework import serializers

from organizations.models import Organization
from organizations.serializers import (
    OrganizationSummarySerializer,
)
from scheduling.models import CalendarOverride


class CalendarOverrideSerializer(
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

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    source_display = serializers.CharField(
        source="get_source_display",
        read_only=True,
    )

    class Meta:
        model = CalendarOverride

        fields = (
            "id",
            "organization",
            "organization_id",
            "date",
            "status",
            "status_display",
            "source",
            "source_display",
            "note",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "source",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        actor = self.context["request"].user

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
                    "مجموعه قابل تغییر نیست."
            })

        date = attrs.get(
            "date",
            getattr(
                self.instance,
                "date",
                None,
            ),
        )

        duplicate = CalendarOverride.objects.filter(
            organization=organization,
            date=date,
        )

        if self.instance:
            duplicate = duplicate.exclude(
                pk=self.instance.pk
            )

        if duplicate.exists():
            raise serializers.ValidationError({
                "date":
                    "برای این تاریخ قبلاً وضعیت ثبت شده است."
            })

        return attrs

    def create(self, validated_data):
        validated_data["created_by"] = (
            self.context["request"].user
        )

        instance = CalendarOverride(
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


class CalendarSettingsSerializer(
    serializers.ModelSerializer
):
    organization_id = serializers.IntegerField(
        source="id",
        read_only=True,
    )

    organization_name = serializers.CharField(
        source="name",
        read_only=True,
    )

    class Meta:
        model = Organization

        fields = (
            "organization_id",
            "organization_name",
            "open_time",
            "close_time",
            "closed_weekdays",
        )

    def validate(self, attrs):
        open_time = attrs.get(
            "open_time",
            self.instance.open_time,
        )

        close_time = attrs.get(
            "close_time",
            self.instance.close_time,
        )

        if close_time <= open_time:
            raise serializers.ValidationError({
                "close_time":
                    "ساعت پایان باید بعد از ساعت شروع باشد."
            })

        return attrs