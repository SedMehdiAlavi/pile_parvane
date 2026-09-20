from rest_framework import serializers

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


    class Meta:

        model = ReportSchedule

        fields = (
            "id",
            "organization",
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



    def validate(self, attrs):

        request = self.context[
            "request"
        ]

        user = request.user


        if (
            not user.is_superuser
            and "organization"
            in attrs
        ):

            raise serializers.ValidationError({
                "organization":
                    "مجاز به تغییر مجموعه نیستید."
            })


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


        return attrs



    def create(
        self,
        validated_data,
    ):

        request = self.context[
            "request"
        ]


        user = request.user


        if not user.is_superuser:

            validated_data[
                "organization"
            ] = user.organization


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