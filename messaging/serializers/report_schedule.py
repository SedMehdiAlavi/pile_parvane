from rest_framework import serializers
from organizations.models import Organization
from operations.models import Instructor
from messaging.services.report_schedule import next_report_run

from messaging.models import (
    BaleTarget,
    ReportDelivery,
    ReportSchedule,
)


class ReportScheduleSerializer(
    serializers.ModelSerializer
):

    target_title = serializers.CharField(
        source="target.title",
        read_only=True,
    )

    organization_name = serializers.CharField(
        source="organization.name",
        read_only=True,
    )
    organization_id = serializers.PrimaryKeyRelatedField(
        source="organization",
        queryset=(
            Organization.objects
            .filter(
                is_active=True
            )
        ),
        write_only=True,
        required=False,
    )

    instructor = serializers.PrimaryKeyRelatedField(
        queryset=Instructor.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )


    class Meta:

        model = ReportSchedule

        fields = (
            "id",
            "organization",
            "organization_id",
            "organization_name",
            "title",
            "report_type",
            "target",
            "target_title",
            "instructor",
            "frequency",
            "send_time",
            "weekday",
            "shift",
            "is_active",
            "next_run_at",
            "last_sent_at",
            "created_by",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "organization",
            "created_by",
            "next_run_at",
            "last_sent_at",
            "created_at",
            "updated_at",
        )


    def validate_target(
        self,
        target,
    ):

        request = self.context[
            "request"
        ]

        user = request.user


        if (
            not user.is_superuser
            and target.organization_id
            != user.organization_id
        ):

            raise serializers.ValidationError(
                "مقصد متعلق به این مجموعه نیست."
            )


        return target



    def validate(
        self,
        attrs,
    ):

        request = self.context[
            "request"
        ]

        user = request.user



        # جلوگیری از تغییر مجموعه بعد از ساخت
        if (
            self.instance
            and
            "organization"
            in attrs
        ):

            raise serializers.ValidationError({
                "organization_id":
                    "مجموعه بعد از ساخت قابل تغییر نیست."
            })



        # کاربر غیر سوپرادمین اجازه انتخاب مجموعه ندارد
        if (
            not user.is_superuser
            and
            "organization"
            in attrs
        ):

            raise serializers.ValidationError({
                "organization_id":
                    "اجازه انتخاب مجموعه را ندارید."
            })

        organization = attrs.get(
            "organization",
            getattr(self.instance, "organization", None),
        )
        if organization is None and not user.is_superuser:
            organization = user.organization
        target = attrs.get(
            "target",
            getattr(self.instance, "target", None),
        )
        if target and organization and target.organization_id != organization.id:
            raise serializers.ValidationError({
                "target": "مقصد بله باید متعلق به همین مجموعه باشد."
            })

        instructor = attrs.get(
            "instructor",
            getattr(self.instance, "instructor", None),
        )
        report_type = attrs.get(
            "report_type",
            getattr(self.instance, "report_type", None),
        )

        if report_type == ReportSchedule.ReportType.FREE_PERSON and instructor is None:
            raise serializers.ValidationError({
                "instructor": "برای گزارش تایم خالی مربی، انتخاب مربی الزامی است."
            })

        if report_type != ReportSchedule.ReportType.FREE_PERSON:
            attrs["instructor"] = None

        if instructor and organization:
            active_membership = instructor.organization_memberships.filter(
                organization=organization,
                is_active=True,
            ).exists()
            if not active_membership:
                raise serializers.ValidationError({
                    "instructor": "مربی باید همکاری فعال با همین مجموعه داشته باشد."
                })

        frequency = attrs.get(
            "frequency",
            getattr(self.instance, "frequency", ReportSchedule.Frequency.DAILY),
        )
        weekday = attrs.get(
            "weekday",
            getattr(self.instance, "weekday", None),
        )
        if frequency == ReportSchedule.Frequency.WEEKLY:
            if weekday is None:
                raise serializers.ValidationError({
                    "weekday": "برای ارسال هفتگی روز الزامی است."
                })
            if weekday not in range(7):
                raise serializers.ValidationError({
                    "weekday": "روز هفته نامعتبر است."
                })
        else:
            attrs["weekday"] = None

        return attrs



    def create(
        self,
        validated_data,
    ):

        request = self.context[
            "request"
        ]

        user = request.user

        if (
            not user.is_superuser
        ):

            validated_data[
                "organization"
            ] = (
                user.organization
            )


        validated_data[
            "created_by"
        ] = user


        instance = super().create(
            validated_data
        )
        if instance.is_active:
            instance.next_run_at = next_report_run(instance)
            instance.save(update_fields=["next_run_at", "updated_at"])
        return instance

    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        instance.next_run_at = (
            next_report_run(instance)
            if instance.is_active
            else None
        )
        instance.save(update_fields=["next_run_at", "updated_at"])
        return instance



class ReportDeliverySerializer(
    serializers.ModelSerializer
):

    target_title = serializers.CharField(
        source="target.title",
        read_only=True,
    )


    class Meta:

        model = ReportDelivery

        fields = (
            "id",
            "target_title",
            "report_type",
            "report_date",
            "scheduled_for",
            "status",
            "message",
            "error",
            "parts",
            "created_at",
        )

        read_only_fields = fields