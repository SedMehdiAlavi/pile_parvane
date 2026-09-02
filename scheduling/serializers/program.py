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

    program_type_display = serializers.CharField(
        source="get_program_type_display",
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
            "service",
            "service_id",
            "room",
            "room_id",
            "created_by",
            "title",
            "program_type",
            "program_type_display",
            "start_date",
            "end_date",
            "weekdays",
            "start_time",
            "duration_minutes",
            "capacity",
            "effective_capacity",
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
                        "organization_id": (
                            "انتخاب مجموعه الزامی است."
                        )
                    })
            else:
                organization = actor.organization
                attrs["organization"] = organization

        elif (
            "organization" in attrs
            and attrs["organization"]
            != self.instance.organization
        ):
            raise serializers.ValidationError({
                "organization_id": (
                    "مجموعهٔ برنامه قابل تغییر نیست."
                )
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
            and service.organization_id != organization.id
        ):
            raise serializers.ValidationError({
                "service_id": (
                    "خدمت باید متعلق به مجموعهٔ برنامه باشد."
                )
            })

        if room and room.organization_id != organization.id:
            raise serializers.ValidationError({
                "room_id": (
                    "اتاق باید متعلق به مجموعهٔ برنامه باشد."
                )
            })

        if (
            self.instance is None or "service" in attrs
        ) and service and not service.is_active:
            raise serializers.ValidationError({
                "service_id": "خدمت انتخاب‌شده غیرفعال است."
            })

        if (
            self.instance is None or "room" in attrs
        ) and room and not room.is_active:
            raise serializers.ValidationError({
                "room_id": "اتاق انتخاب‌شده غیرفعال است."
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