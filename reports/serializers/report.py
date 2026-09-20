from rest_framework import serializers

from messaging.models import BaleTarget
from operations.models import (
    Instructor,
)
from organizations.models import (
    Organization,
)

from reports.services import (
    ReportShift,
    ReportType,
)


REPORT_TYPE_CHOICES = (
    (
        ReportType.DAILY,
        "برنامه روز",
    ),
    (
        ReportType.FOLLOWUPS,
        "پیگیری‌ها",
    ),
    (
        ReportType.LEADS,
        "وضعیت لیدها",
    ),
    (
        ReportType.REGISTRATIONS,
        "وضعیت ثبت‌نام‌ها",
    ),
    (
        ReportType.FREE_DAY,
        "تایم خالی روز",
    ),
    (
        ReportType.FREE_PERSON,
        "تایم خالی مربی",
    ),
)


REPORT_SHIFT_CHOICES = (
    (
        ReportShift.ALL,
        "همه",
    ),
    (
        ReportShift.MORNING,
        "صبح",
    ),
    (
        ReportShift.EVENING,
        "عصر",
    ),
)


class ReportRequestSerializer(
    serializers.Serializer
):
    organization_id = (
        serializers.PrimaryKeyRelatedField(
            source="organization",
            queryset=(
                Organization.objects
                .filter(is_active=True)
            ),
            required=False,
        )
    )

    report_type = (
        serializers.ChoiceField(
            choices=(
                REPORT_TYPE_CHOICES
            )
        )
    )

    report_date = (
        serializers.DateField()
    )

    shift = serializers.ChoiceField(
        choices=(
            REPORT_SHIFT_CHOICES
        ),
        default=ReportShift.ALL,
    )

    instructor_id = (
        serializers.PrimaryKeyRelatedField(
            source="instructor",
            queryset=(
                Instructor.objects
                .filter(is_active=True)
            ),
            required=False,
            allow_null=True,
        )
    )

    def validate(self, attrs):
        actor = self.context[
            "request"
        ].user

        organization = attrs.get(
            "organization"
        )

        if actor.is_superuser:
            if organization is None:
                raise serializers.ValidationError({
                    "organization_id":
                        "انتخاب مجموعه الزامی است."
                })

        else:
            organization = (
                actor.organization
            )

            attrs["organization"] = (
                organization
            )


        instructor = attrs.get(
            "instructor"
        )


        if (
            attrs["report_type"]
            == ReportType.FREE_PERSON
            and instructor is None
        ):
            raise serializers.ValidationError({
                "instructor_id":
                    "انتخاب مربی الزامی است."
            })


        if instructor:
            membership = (
                instructor
                .organization_memberships
                .filter(
                    organization=organization,
                    is_active=True,
                )
                .exists()
            )

            if not membership:
                raise serializers.ValidationError({
                    "instructor_id":
                        "این مربی همکاری فعال با مجموعه ندارد."
                })


        return attrs


class ReportSendSerializer(
    ReportRequestSerializer
):
    target_id = (
        serializers.PrimaryKeyRelatedField(
            source="target",
            queryset=(
                BaleTarget.objects
                .filter(is_active=True)
            ),
            required=False,
            allow_null=True,
        )
    )

    chat_id = serializers.RegexField(
        regex=r"^-?\d+$",
        required=False,
        allow_blank=True,
    )

    def validate(self, attrs):
        attrs = super().validate(
            attrs
        )

        target = attrs.get(
            "target"
        )

        chat_id = (
            attrs.get(
                "chat_id",
                "",
            )
            .strip()
        )


        if bool(target) == bool(chat_id):
            raise serializers.ValidationError({
                "target_id":
                    "دقیقاً یکی از مقصد ذخیره‌شده یا Chat ID را انتخاب کنید."
            })


        organization = attrs[
            "organization"
        ]


        if (
            target
            and target.organization_id
            != organization.id
        ):
            raise serializers.ValidationError({
                "target_id":
                    "مقصد باید متعلق به همین مجموعه باشد."
            })


        actor = self.context[
            "request"
        ].user


        if (
            chat_id
            and not actor.is_superuser
            and not actor.has_perm(
                "messaging.manage_sending_center"
            )
        ):
            raise serializers.ValidationError({
                "chat_id":
                    "اجازه ارسال به Chat ID دلخواه را ندارید."
            })


        attrs["chat_id"] = (
            target.chat_id
            if target
            else chat_id
        )

        return attrs