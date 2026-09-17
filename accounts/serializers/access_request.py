import uuid

from rest_framework import serializers

from accounts.models import (
    AccessRequest,
)
from accounts.serializers.summary import (
    UserSummarySerializer,
)
from accounts.services import (
    ALLOWED_ROLES,
    create_access_request,
)
from organizations.models import Organization
from organizations.serializers import (
    OrganizationSummarySerializer,
)


ROLE_CHOICES = (
    (
        "organization_admin",
        "مدیر مجموعه",
    ),
    (
        "scheduler",
        "برنامه‌ریز",
    ),
    (
        "crm_operator",
        "اپراتور CRM",
    ),
    (
        "viewer",
        "مشاهده‌گر",
    ),
)


class AccessRequestCreateSerializer(
    serializers.Serializer
):
    organization_id = (
        serializers.PrimaryKeyRelatedField(
            source="organization",
            queryset=(
                Organization.objects
                .filter(
                    is_active=True
                )
            ),
        )
    )

    operation_id = (
        serializers.UUIDField(
            default=uuid.uuid4,
        )
    )

    name = serializers.CharField(
        max_length=150,
    )

    username = serializers.CharField(
        max_length=150,
    )

    email = serializers.EmailField()

    mobile = serializers.CharField(
        max_length=11,
    )

    position = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
        default="",
    )

    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    password_confirm = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate(self, attrs):
        if (
            attrs["password"]
            != attrs[
                "password_confirm"
            ]
        ):
            raise serializers.ValidationError({
                "password_confirm":
                    "تکرار رمز عبور صحیح نیست."
            })

        return attrs

    def create(
        self,
        validated_data,
    ):
        validated_data.pop(
            "password_confirm"
        )

        return create_access_request(
            **validated_data
        )


class AccessRequestPublicSerializer(
    serializers.ModelSerializer
):
    organization = (
        OrganizationSummarySerializer(
            read_only=True,
        )
    )

    status_display = (
        serializers.CharField(
            source="get_status_display",
            read_only=True,
        )
    )

    class Meta:
        model = AccessRequest

        fields = (
            "public_id",
            "organization",
            "name",
            "email",
            "status",
            "status_display",
            "email_verified_at",
            "email_delivery_status",
            "next_code_send_at",
            "created_at",
        )

        read_only_fields = fields


class AccessRequestAdminSerializer(
    serializers.ModelSerializer
):
    organization = (
        OrganizationSummarySerializer(
            read_only=True,
        )
    )

    reviewed_by = (
        UserSummarySerializer(
            read_only=True,
        )
    )

    approved_user = (
        UserSummarySerializer(
            read_only=True,
        )
    )

    status_display = (
        serializers.CharField(
            source="get_status_display",
            read_only=True,
        )
    )

    email_delivery_status_display = (
        serializers.CharField(
            source=(
                "get_email_delivery_status_display"
            ),
            read_only=True,
        )
    )

    class Meta:
        model = AccessRequest

        fields = (
            "id",
            "public_id",
            "organization",
            "name",
            "username",
            "email",
            "mobile",
            "position",
            "status",
            "status_display",
            "email_verified_at",
            "email_delivery_status",
            "email_delivery_status_display",
            "email_error",
            "last_code_sent_at",
            "reviewed_by",
            "reviewed_at",
            "approved_user",
            "review_note",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields


class VerifyAccessRequestEmailSerializer(
    serializers.Serializer
):
    code = serializers.RegexField(
        regex=r"^\d{6}$",
        error_messages={
            "invalid":
                "کد باید ۶ رقم باشد."
        },
    )


class ApproveAccessRequestSerializer(
    serializers.Serializer
):
    role = serializers.ChoiceField(
        choices=ROLE_CHOICES,
    )

    review_note = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )

    def validate_role(self, value):
        if value not in ALLOWED_ROLES:
            raise serializers.ValidationError(
                "نقش معتبر نیست."
            )

        return value


class RejectAccessRequestSerializer(
    serializers.Serializer
):
    review_note = serializers.CharField()

    def validate_review_note(
        self,
        value,
    ):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "ثبت دلیل رد درخواست الزامی است."
            )

        return value