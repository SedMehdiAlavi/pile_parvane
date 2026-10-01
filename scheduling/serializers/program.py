from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from operations.models import Room, Service
from operations.serializers import (
    RoomSummarySerializer,
    ServiceSummarySerializer,
)
from organizations.models import Organization
from organizations.serializers import OrganizationSummarySerializer
from scheduling.models import Program, ProgramSchedule
from scheduling.services.program_instructor_conflicts import (
    validate_program_instructors_have_no_conflicts,
)
from scheduling.services.program_schedules import (
    apply_primary_schedule_to_program,
    current_schedule_data,
    find_overlapping_schedule_pair,
    sync_program_schedules,
)


class ProgramScheduleSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(required=False)

    class Meta:
        model = ProgramSchedule
        fields = (
            "id",
            "weekdays",
            "start_time",
            "duration_minutes",
            "position",
        )
        read_only_fields = ("position",)

    def validate_weekdays(self, value):
        if len(value) != len(set(value)):
            raise serializers.ValidationError(
                "روزهای هفته نباید تکراری باشند."
            )
        if any(type(day) is not int or day not in range(7) for day in value):
            raise serializers.ValidationError(
                "روزهای هفته باید عددی بین ۰ تا ۶ باشند."
            )
        return value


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

    schedules = ProgramScheduleSerializer(
        many=True,
        required=False,
    )

    # Legacy write-only aliases keep older API callers (including the smart
    # schedule action) compatible while the public UI uses `schedules`.
    weekdays = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
    )
    start_time = serializers.TimeField(
        write_only=True,
        required=False,
    )
    duration_minutes = serializers.IntegerField(
        write_only=True,
        required=False,
        min_value=1,
    )

    schedule_type_display = serializers.CharField(
        source="get_schedule_type_display",
        read_only=True,
    )

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    class Meta:
        model = Program
        fields = (
            "id",
            "organization",
            "organization_id",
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
            "schedules",
            "capacity",
            "age_min_months",
            "age_max_months",
            "tuition",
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

    @staticmethod
    def _raise_model_validation(exc):
        if hasattr(exc, "message_dict"):
            raise serializers.ValidationError(exc.message_dict) from exc
        raise serializers.ValidationError(exc.messages) from exc

    def _promote_legacy_schedule_fields(self, attrs):
        legacy_fields = (
            "weekdays",
            "start_time",
            "duration_minutes",
        )
        present = [field for field in legacy_fields if field in attrs]

        if "schedules" not in attrs and present:
            if self.instance is not None:
                schedules = current_schedule_data(self.instance)
            else:
                schedules = []

            if not schedules:
                schedules = [{
                    "weekdays": list(getattr(self.instance, "weekdays", []) or []) if self.instance else [],
                    "start_time": getattr(self.instance, "start_time", None) if self.instance else None,
                    "duration_minutes": getattr(self.instance, "duration_minutes", None) if self.instance else None,
                }]

            primary = dict(schedules[0])
            mapping = {
                "weekdays": "weekdays",
                "start_time": "start_time",
                "duration_minutes": "duration_minutes",
            }
            for field in present:
                primary[mapping[field]] = attrs[field]
            schedules[0] = primary
            attrs["schedules"] = schedules

        for field in legacy_fields:
            attrs.pop(field, None)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        self._promote_legacy_schedule_fields(attrs)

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
                "organization_id": "مجموعهٔ خدمت قابل تغییر نیست."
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
                "service_id": "دسته‌بندی خدمات باید متعلق به مجموعهٔ خدمت باشد."
            })

        if (
            room
            and organization
            and room.organization_id != organization.id
        ):
            raise serializers.ValidationError({
                "room_id": "اتاق باید متعلق به مجموعهٔ خدمت باشد."
            })

        if (
            (self.instance is None or "service" in attrs)
            and service
            and not service.is_active
        ):
            raise serializers.ValidationError({
                "service_id": "دسته‌بندی خدمات انتخاب‌شده غیرفعال است."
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

        if "schedules" in attrs:
            schedules = attrs["schedules"]
        elif self.instance is not None:
            schedules = current_schedule_data(self.instance)
        else:
            schedules = []

        if self.instance is None and not schedules:
            raise serializers.ValidationError({
                "schedules": "حداقل یک سانس برای خدمت تعریف کنید."
            })

        if len(schedules) > 30:
            raise serializers.ValidationError({
                "schedules": "حداکثر ۳۰ سانس برای هر خدمت قابل ثبت است."
            })

        signatures = set()
        for index, schedule in enumerate(schedules, start=1):
            weekdays = list(schedule.get("weekdays") or [])
            if schedule_type == Program.ScheduleType.RECURRING and not weekdays:
                raise serializers.ValidationError({
                    "schedules": (
                        f"برای سانس {index} حداقل یک روز هفته انتخاب کنید."
                    )
                })

            start_time = schedule.get("start_time")
            duration = schedule.get("duration_minutes")
            if start_time is None or not duration:
                raise serializers.ValidationError({
                    "schedules": f"زمان و مدت سانس {index} را کامل کنید."
                })

            signature = (
                tuple(sorted(weekdays)),
                start_time,
                int(duration),
            )
            if signature in signatures:
                raise serializers.ValidationError({
                    "schedules": f"سانس {index} با سانس دیگری زمان‌بندی یکسان دارد."
                })
            signatures.add(signature)

        overlap = find_overlapping_schedule_pair(
            schedule_type=schedule_type,
            schedules_data=schedules,
        )
        if overlap:
            left, right = overlap
            raise serializers.ValidationError({
                "schedules": (
                    f"سانس‌های {left} و {right} در زمان برگزاری با هم تداخل دارند."
                )
            })

        if schedule_type == Program.ScheduleType.ONE_TIME:
            if repeat_mode:
                raise serializers.ValidationError({
                    "repeat_mode": (
                        "برای خدمت تک‌جلسه‌ای روش ساخت جلسات را خالی بگذارید."
                    )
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

        if schedule_type == Program.ScheduleType.RECURRING:
            schedule_fields_submitted = any(
                field in attrs
                for field in (
                    "schedule_type",
                    "repeat_mode",
                    "session_count",
                    "schedules",
                    "start_date",
                )
            )

            if not repeat_mode and (
                self.instance is None or schedule_fields_submitted
            ):
                raise serializers.ValidationError({
                    "repeat_mode": (
                        "برای خدمت تکرارشونده روش ساخت جلسات را انتخاب کنید."
                    )
                })

            if (
                repeat_mode in {Program.RepeatMode.COUNT, Program.RepeatMode.OPEN}
                and not session_count
            ):
                raise serializers.ValidationError({
                    "session_count": "تعداد جلسات باید حداقل ۱ باشد."
                })

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        schedules_data = validated_data.pop("schedules", [])
        program = Program(
            created_by=self.context["request"].user,
            **validated_data,
        )
        apply_primary_schedule_to_program(program, schedules_data)

        try:
            program.full_clean()
            program.save()
            sync_program_schedules(
                program=program,
                schedules_data=schedules_data,
            )
            program.save(
                update_fields=[
                    "weekdays",
                    "start_time",
                    "duration_minutes",
                    "updated_at",
                ]
            )
        except DjangoValidationError as exc:
            self._raise_model_validation(exc)

        return program

    @transaction.atomic
    def update(self, instance, validated_data):
        schedules_data = validated_data.pop("schedules", None)
        schedule_affecting_change = (
            schedules_data is not None
            or any(
                field in validated_data
                for field in (
                    "schedule_type",
                    "repeat_mode",
                    "session_count",
                    "start_date",
                    "end_date",
                )
            )
        )

        for field, value in validated_data.items():
            setattr(instance, field, value)

        if schedules_data is not None:
            apply_primary_schedule_to_program(instance, schedules_data)

        try:
            instance.full_clean()
            instance.save()
            if schedules_data is not None:
                sync_program_schedules(
                    program=instance,
                    schedules_data=schedules_data,
                )
                instance.save(
                    update_fields=[
                        "weekdays",
                        "start_time",
                        "duration_minutes",
                        "updated_at",
                    ]
                )

            if (
                instance.status == Program.Status.DRAFT
                and schedule_affecting_change
            ):
                validate_program_instructors_have_no_conflicts(instance)
        except DjangoValidationError as exc:
            self._raise_model_validation(exc)

        return instance
