from rest_framework import serializers
from organizations.models import Organization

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
            "frequency",
            "send_time",
            "weekday",
            "shift",
            "is_active",
            "created_by",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "organization",
            "created_by",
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



        # بررسی ارسال هفتگی
        if (
            attrs.get(
                "frequency"
            )
            ==
            ReportSchedule.Frequency.WEEKLY
            and
            attrs.get(
                "weekday"
            )
            is None
        ):

            raise serializers.ValidationError({
                "weekday":
                    "برای ارسال هفتگی روز الزامی است."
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


        return super().create(
            validated_data
        )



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
            "status",
            "message",
            "error",
            "parts",
            "created_at",
        )

        read_only_fields = fields