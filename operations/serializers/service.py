from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from operations.models import (
    ProgramType,
    Room,
    Service,
    ServiceSchedule,
)
from organizations.models import Organization
from organizations.serializers import OrganizationSummarySerializer

from operations.serializers.program_type import ProgramTypeSummarySerializer
from operations.serializers.summary import RoomSummarySerializer


class ServiceScheduleSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(required=False)

    class Meta:
        model = ServiceSchedule
        fields = (
            "id",
            "title",
            "weekdays",
            "start_time",
            "duration_minutes",
            "position",
        )
        read_only_fields = ("position",)

    def validate_weekdays(self, value):
        if not value:
            raise serializers.ValidationError(
                "برای هر سانس حداقل یک روز هفته انتخاب کنید."
            )

        if len(value) != len(set(value)):
            raise serializers.ValidationError(
                "روزهای هفته نباید تکراری باشند."
            )

        if any(type(day) is not int or day not in range(7) for day in value):
            raise serializers.ValidationError(
                "روزهای هفته باید عددی بین ۰ تا ۶ باشند."
            )

        return value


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

    program_type = ProgramTypeSummarySerializer(
        read_only=True,
    )

    program_type_id = serializers.PrimaryKeyRelatedField(
        source="program_type",
        queryset=ProgramType.objects.filter(is_active=True),
        write_only=True,
        required=False,
        allow_null=True,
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

    schedules = ServiceScheduleSerializer(
        many=True,
        required=False,
    )

    shift_count = serializers.IntegerField(
        read_only=True,
    )

    active_program_count = serializers.SerializerMethodField()
    future_session_count = serializers.SerializerMethodField()

    class Meta:
        model = Service
        fields = (
            "id",
            "organization",
            "organization_id",
            "program_type",
            "program_type_id",
            "title",
            "description",
            "capacity",
            "age_min_months",
            "age_max_months",
            "tuition",
            "rooms",
            "room_ids",
            "schedules",
            "shift_count",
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

        program_type = attrs.get(
            "program_type",
            getattr(self.instance, "program_type", None),
        )

        if (
            program_type
            and organization
            and program_type.organization_id != organization.id
        ):
            raise serializers.ValidationError({
                "program_type_id": "نوع برنامه باید متعلق به همین مجموعه باشد."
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

        schedules = attrs.get("schedules")
        if schedules is not None and len(schedules) > 30:
            raise serializers.ValidationError({
                "schedules": "حداکثر ۳۰ سانس برای هر خدمت قابل ثبت است."
            })

        return attrs

    @staticmethod
    def _raise_model_validation(exc):
        if hasattr(exc, "message_dict"):
            raise serializers.ValidationError(exc.message_dict) from exc
        raise serializers.ValidationError(exc.messages) from exc

    def _save_schedules(self, service, schedules_data):
        existing = {
            schedule.id: schedule
            for schedule in service.schedules.all()
        }
        kept_ids = set()

        for position, raw_data in enumerate(schedules_data):
            data = dict(raw_data)
            schedule_id = data.pop("id", None)

            if schedule_id is not None:
                schedule = existing.get(schedule_id)
                if schedule is None:
                    raise serializers.ValidationError({
                        "schedules": (
                            f"سانس با شناسه {schedule_id} متعلق به این خدمت نیست."
                        )
                    })
                kept_ids.add(schedule_id)
            else:
                schedule = ServiceSchedule(service=service)

            for field, value in data.items():
                setattr(schedule, field, value)

            schedule.position = position

            try:
                schedule.full_clean()
            except DjangoValidationError as exc:
                self._raise_model_validation(exc)

            schedule.save()
            kept_ids.add(schedule.id)

        service.schedules.exclude(id__in=kept_ids).delete()

    @transaction.atomic
    def create(self, validated_data):
        rooms = validated_data.pop("rooms", [])
        schedules_data = validated_data.pop("schedules", [])

        service = Service(**validated_data)

        try:
            service.full_clean()
        except DjangoValidationError as exc:
            self._raise_model_validation(exc)

        service.save()
        service.rooms.set(rooms)
        self._save_schedules(service, schedules_data)
        return service

    @transaction.atomic
    def update(self, instance, validated_data):
        rooms = validated_data.pop("rooms", None)
        schedules_data = validated_data.pop("schedules", None)

        for field, value in validated_data.items():
            setattr(instance, field, value)

        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            self._raise_model_validation(exc)

        instance.save()

        if rooms is not None:
            instance.rooms.set(rooms)

        if schedules_data is not None:
            self._save_schedules(instance, schedules_data)

        return instance
