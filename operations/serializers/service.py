from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from operations.models import Room, Service
from organizations.models import Organization
from organizations.serializers import OrganizationSummarySerializer

from operations.serializers.summary import RoomSummarySerializer


class ServiceSerializer(serializers.ModelSerializer):
    organization = OrganizationSummarySerializer(
        read_only=True,
    )

    organization_id = serializers.PrimaryKeyRelatedField(
        source="organization",
        queryset=Organization.objects.filter(is_active=True),
        write_only=True,
        required=False,
    )

    rooms = RoomSummarySerializer(
        many=True,
        read_only=True,
    )

    room_ids = serializers.PrimaryKeyRelatedField(
        source="rooms",
        queryset=Room.objects.filter(is_active=True),
        write_only=True,
        many=True,
        required=False,
    )

    active_program_count = serializers.SerializerMethodField()
    future_session_count = serializers.SerializerMethodField()

    class Meta:
        model = Service
        fields = (
            "id",
            "organization",
            "organization_id",
            "title",
            "description",
            "capacity",
            "age_min_months",
            "age_max_months",
            "tuition",
            "rooms",
            "room_ids",
            "active_program_count",
            "future_session_count",
            "is_active",
            "registration_open",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "is_active",
            "created_at",
            "updated_at",
        )

    def get_active_program_count(self, obj):
        from scheduling.models import Program
        return obj.programs.exclude(
            status__in=[Program.Status.COMPLETED, Program.Status.CANCELLED]
        ).count()

    def get_future_session_count(self, obj):
        from django.utils import timezone
        from scheduling.models import Session
        return Session.objects.filter(
            program__service=obj,
            status=Session.Status.SCHEDULED,
            starts_at__gte=timezone.now(),
        ).count()

    def validate(self, attrs):
        attrs = super().validate(attrs)

        request = self.context["request"]
        actor = request.user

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
                "organization_id": "مجموعهٔ خدمت قابل تغییر نیست."
            })

        title = attrs.get(
            "title",
            getattr(self.instance, "title", None),
        )

        duplicate_query = Service.objects.filter(
            organization=organization,
            title=title,
        )

        if self.instance is not None:
            duplicate_query = duplicate_query.exclude(pk=self.instance.pk)

        if duplicate_query.exists():
            raise serializers.ValidationError({
                "title": "خدمتی با این عنوان در مجموعه وجود دارد."
            })

        age_min = attrs.get(
            "age_min_months",
            getattr(self.instance, "age_min_months", 0),
        )
        age_max = attrs.get(
            "age_max_months",
            getattr(self.instance, "age_max_months", None),
        )

        if age_max is not None and age_max < age_min:
            raise serializers.ValidationError({
                "age_max_months": "حداکثر سن نمی‌تواند کمتر از حداقل سن باشد."
            })

        if "rooms" in attrs:
            invalid_rooms = [
                room.title
                for room in attrs["rooms"]
                if (
                    room.organization_id != organization.id
                    or not room.is_active
                )
            ]

            if invalid_rooms:
                raise serializers.ValidationError({
                    "room_ids": (
                        "همه اتاق‌ها باید فعال و متعلق به مجموعهٔ خدمت باشند: "
                        + "، ".join(invalid_rooms)
                    )
                })

        return attrs

    @staticmethod
    def _raise_model_validation(exc):
        if hasattr(exc, "message_dict"):
            raise serializers.ValidationError(exc.message_dict) from exc
        raise serializers.ValidationError(exc.messages) from exc

    @transaction.atomic
    def create(self, validated_data):
        rooms = validated_data.pop("rooms", [])
        service = Service(**validated_data)

        try:
            service.full_clean()
        except DjangoValidationError as exc:
            self._raise_model_validation(exc)

        service.save()
        service.rooms.set(rooms)
        return service

    @transaction.atomic
    def update(self, instance, validated_data):
        rooms = validated_data.pop("rooms", None)

        for field, value in validated_data.items():
            setattr(instance, field, value)

        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            self._raise_model_validation(exc)

        instance.save()

        if rooms is not None:
            instance.rooms.set(rooms)

        return instance
