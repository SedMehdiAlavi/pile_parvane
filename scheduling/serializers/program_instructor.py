from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from operations.models import (
    Instructor,
    OrganizationInstructor,
)
from operations.serializers import InstructorSummarySerializer
from scheduling.models import ProgramInstructor
from scheduling.services.program_instructor_conflicts import (
    find_instructor_program_conflict,
)


class ProgramInstructorSerializer(
    serializers.ModelSerializer
):
    instructor = InstructorSummarySerializer(
        read_only=True,
    )

    instructor_id = serializers.PrimaryKeyRelatedField(
        source="instructor",
        queryset=Instructor.objects.filter(is_active=True),
        write_only=True,
        required=False,
    )

    assigned_by = UserSummarySerializer(read_only=True)

    role_display = serializers.CharField(
        source="get_role_display",
        read_only=True,
    )

    class Meta:
        model = ProgramInstructor
        fields = (
            "id",
            "instructor",
            "instructor_id",
            "assigned_by",
            "role",
            "role_display",
            "assigned_at",
            "notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "assigned_by",
            "assigned_at",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        attrs = super().validate(attrs)
        program = self.context["program"]

        instructor = attrs.get(
            "instructor",
            getattr(self.instance, "instructor", None),
        )

        role = attrs.get(
            "role",
            getattr(
                self.instance,
                "role",
                ProgramInstructor.Role.ASSISTANT,
            ),
        )

        if self.instance is None and instructor is None:
            raise serializers.ValidationError({
                "instructor_id": "انتخاب مربی الزامی است."
            })

        if (
            self.instance is not None
            and "instructor" in attrs
            and instructor != self.instance.instructor
        ):
            raise serializers.ValidationError({
                "instructor_id": (
                    "مربی یک تخصیص قابل تغییر نیست؛ "
                    "تخصیص قبلی را حذف و مورد جدید ایجاد کنید."
                )
            })

        if instructor and not instructor.is_active:
            raise serializers.ValidationError({
                "instructor_id": (
                    "مربی انتخاب‌شده در سیستم غیرفعال است."
                )
            })

        if instructor:
            has_active_membership = (
                OrganizationInstructor.objects.filter(
                    organization_id=program.organization_id,
                    instructor=instructor,
                    is_active=True,
                ).exists()
            )

            if not has_active_membership:
                raise serializers.ValidationError({
                    "instructor_id": (
                        "این مربی همکاری فعالی با مجموعه ندارد."
                    )
                })

            duplicate_query = (
                ProgramInstructor.objects.filter(
                    program=program,
                    instructor=instructor,
                )
            )

            if self.instance is not None:
                duplicate_query = duplicate_query.exclude(
                    pk=self.instance.pk,
                )

            if duplicate_query.exists():
                raise serializers.ValidationError({
                    "instructor_id": (
                        "این مربی قبلاً به برنامه اضافه شده است."
                    )
                })

            conflict = find_instructor_program_conflict(
                program=program,
                instructor_id=instructor.id,
            )
            if conflict:
                raise serializers.ValidationError({
                    "instructor_id": (
                        f"مربی «{instructor.full_name}» تداخل زمانی دارد: "
                        f"{conflict['message']}"
                    )
                })

        if role == ProgramInstructor.Role.PRIMARY:
            primary_query = ProgramInstructor.objects.filter(
                program=program,
                role=ProgramInstructor.Role.PRIMARY,
            )

            if self.instance is not None:
                primary_query = primary_query.exclude(
                    pk=self.instance.pk,
                )

            if primary_query.exists():
                raise serializers.ValidationError({
                    "role": (
                        "این برنامه قبلاً مربی اصلی دارد."
                    )
                })

        return attrs

    def create(self, validated_data):
        program = self.context["program"]
        actor = self.context["request"].user

        assignment = ProgramInstructor(
            program=program,
            assigned_by=actor,
            **validated_data,
        )

        try:
            with transaction.atomic():
                assignment.full_clean()
                assignment.save()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc
        except IntegrityError as exc:
            raise serializers.ValidationError({
                "detail": (
                    "این تخصیص با یکی از محدودیت‌های برنامه "
                    "تداخل دارد."
                )
            }) from exc

        return assignment

    def update(self, instance, validated_data):
        validated_data.pop("instructor", None)

        for field, value in validated_data.items():
            setattr(instance, field, value)

        try:
            with transaction.atomic():
                instance.full_clean()
                instance.save()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc
        except IntegrityError as exc:
            raise serializers.ValidationError({
                "detail": (
                    "این تغییر با یکی از محدودیت‌های برنامه "
                    "تداخل دارد."
                )
            }) from exc

        return instance