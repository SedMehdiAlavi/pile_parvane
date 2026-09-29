from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from operations.models import Room, Service
from operations.serializers import (
    RoomSummarySerializer,
    ServiceSummarySerializer,
)
from organizations.models import Organization
from organizations.serializers import OrganizationSummarySerializer
from scheduling.models import Program


class ProgramSerializer(serializers.ModelSerializer):
    organization = OrganizationSummarySerializer(
        read_only=True,
    )

    organization_id = serializers.PrimaryKeyRelatedField(
        source="organization",
        queryset=Organization.objects.filter(is_active=True),
        write_only=True,
        required=False,
    )

    repeat_mode_display = serializers.CharField(
        source="get_repeat_mode_display",
        read_only=True,
    )

    service = ServiceSummarySerializer(read_only=True)

    service_id = serializers.PrimaryKeyRelatedField(
        source="service",
        queryset=Service.objects.filter(is_active=True),
        write_only=True,
    )

    room = RoomSummarySerializer(read_only=True)

    room_id = serializers.PrimaryKeyRelatedField(
        source="room",
        queryset=Room.objects.filter(is_active=True),
        write_only=True,
    )

    created_by = UserSummarySerializer(read_only=True)

    schedule_type_display = serializers.CharField(
        source="get_schedule_type_display",
        read_only=True,
    )

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    effective_capacity = serializers.IntegerField(
        read_only=True,
    )

    class Meta:
        model = Program
        fields = (
            "id",
            "organization",
            "organization_id",
            "session_name",
            "repeat_mode",
            "repeat_mode_display",
            "session_count",
            "service",
            "service_id",
            "room",
            "room_id",
            "created_by",
            "title",
            "schedule_type",
            "schedule_type_display",
            "start_date",
            "end_date",
            "weekdays",
            "start_time",
            "duration_minutes",
            "capacity",
            "effective_capacity",
            "notify_schedule_changes",
            "reminder_enabled",
            "reminder_minutes_before",
            "reminder_note",
            "status",
            "status_display",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "created_by",
            "status",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        attrs = super().validate(attrs)
        actor = self.context["request"].user

        organization = attrs.get(
            "organization",
            getattr(self.instance, "organization", None),
        )

        if self.instance is None:
            if actor.is_superuser:
                if organization is None:
                    raise serializers.ValidationError({
                        "organization_id": "انتخاب مجموعه الزامی است."
                    })
            else:
                organization = actor.organization
                attrs["organization"] = organization

        elif (
            "organization" in attrs
            and attrs["organization"] != self.instance.organization
        ):
            raise serializers.ValidationError({
                "organization_id": "مجموعهٔ برنامه قابل تغییر نیست."
            })

        service = attrs.get(
            "service",
            getattr(self.instance, "service", None),
        )
        room = attrs.get(
            "room",
            getattr(self.instance, "room", None),
        )

        if (
            service
            and organization
            and service.organization_id != organization.id
        ):
            raise serializers.ValidationError({
                "service_id": "خدمت باید متعلق به مجموعهٔ برنامه باشد."
            })

        if (
            room
            and organization
            and room.organization_id != organization.id
        ):
            raise serializers.ValidationError({
                "room_id": "اتاق باید متعلق به مجموعهٔ برنامه باشد."
            })

        if (
            (self.instance is None or "service" in attrs)
            and service
            and not service.is_active
        ):
            raise serializers.ValidationError({
                "service_id": "خدمت انتخاب‌شده غیرفعال است."
            })

        if (
            (self.instance is None or "room" in attrs)
            and room
            and not room.is_active
        ):
            raise serializers.ValidationError({
                "room_id": "اتاق انتخاب‌شده غیرفعال است."
            })

        schedule_type = attrs.get(
            "schedule_type",
            getattr(self.instance, "schedule_type", None),
        )
        repeat_mode = attrs.get(
            "repeat_mode",
            getattr(self.instance, "repeat_mode", ""),
        )
        session_count = attrs.get(
            "session_count",
            getattr(self.instance, "session_count", None),
        )
        weekdays = attrs.get(
            "weekdays",
            getattr(self.instance, "weekdays", []),
        )

        if schedule_type == Program.ScheduleType.ONE_TIME:
            if repeat_mode:
                raise serializers.ValidationError({
                    "repeat_mode": (
                        "برای برنامه تک‌جلسه‌ای روش ساخت جلسات را خالی بگذارید."
                    )
                })

            if session_count not in (None, 1):
                raise serializers.ValidationError({
                    "session_count": "تعداد جلسات برنامه تک‌جلسه‌ای باید ۱ باشد."
                })

        if schedule_type == Program.ScheduleType.RECURRING:
            schedule_fields_submitted = any(
                field in attrs
                for field in (
                    "schedule_type",
                    "repeat_mode",
                    "session_count",
                    "weekdays",
                    "start_date",
                    "start_time",
                    "duration_minutes",
                )
            )

            if not repeat_mode and (
                self.instance is None or schedule_fields_submitted
            ):
                raise serializers.ValidationError({
                    "repeat_mode": (
                        "برای برنامه تکرارشونده روش ساخت جلسات را انتخاب کنید."
                    )
                })

            if not weekdays:
                raise serializers.ValidationError({
                    "weekdays": (
                        "برای برنامه تکرارشونده حداقل یک روز هفته انتخاب کنید."
                    )
                })

        return attrs

    def create(self, validated_data):
        program = Program(
            created_by=self.context["request"].user,
            **validated_data,
        )

        try:
            program.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc

        program.save()
        return program

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)

        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc

        instance.save()
        return instance
