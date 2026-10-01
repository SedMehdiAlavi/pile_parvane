from rest_framework import serializers

from crm.models import (
    CONTACT_METHODS,
    Child,
    Lead,
)
from operations.models import Service


class PublicRegistrationSerializer(
    serializers.Serializer
):
    operation_id = serializers.UUIDField()

    parent_name = serializers.CharField(
        max_length=200,
    )

    phone = serializers.CharField(
        max_length=30,
    )

    phone2 = serializers.CharField(
        max_length=30,
        required=False,
        allow_blank=True,
    )

    city = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
    )

    contact_methods = serializers.ListField(
        child=serializers.ChoiceField(
            choices=sorted(CONTACT_METHODS),
        ),
        required=False,
    )

    preferred_contact = serializers.ChoiceField(
        choices=sorted(CONTACT_METHODS),
        required=False,
        allow_blank=True,
    )

    messenger_id = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    child_name = serializers.CharField(
        max_length=200,
    )

    birth_date = serializers.DateField()

    gender = serializers.ChoiceField(
        choices=Child.Gender.choices,
        required=False,
        allow_blank=True,
    )

    concern = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    service_id = serializers.PrimaryKeyRelatedField(
        source="service",
        queryset=Service.objects.filter(
            is_active=True,
            registration_open=True,
        ),
    )

    source = serializers.ChoiceField(
        choices=Lead.Source.choices,
        default=Lead.Source.WEBSITE,
    )

    receipt = serializers.FileField(
        required=False,
    )

    amount = serializers.DecimalField(
        max_digits=14,
        decimal_places=0,
        min_value=0,
        required=False,
        allow_null=True,
    )

    payment_date = serializers.DateField(
        required=False,
        allow_null=True,
    )

    def validate_phone(self, value):
        value = normalize_phone(value)

        if (
            len(value) != 11
            or not value.startswith("09")
        ):
            raise serializers.ValidationError(
                "شماره موبایل معتبر نیست."
            )

        return value

    def validate_phone2(self, value):
        if not value:
            return ""

        value = normalize_phone(value)

        if (
            len(value) != 11
            or not value.startswith("09")
        ):
            raise serializers.ValidationError(
                "شماره موبایل دوم معتبر نیست."
            )

        return value

    def validate_receipt(self, file):
        if file.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "حجم رسید نباید بیشتر از ۵ مگابایت باشد."
            )

        allowed = {
            "image/jpeg",
            "image/png",
            "application/pdf",
        }

        if file.content_type not in allowed:
            raise serializers.ValidationError(
                "فقط JPG، PNG یا PDF مجاز است."
            )

        return file

    def validate(self, attrs):
        organization = self.context[
            "organization"
        ]

        service = attrs["service"]

        if (
            service.organization_id
            != organization.id
        ):
            raise serializers.ValidationError({
                "service_id":
                    "دسته‌بندی خدمات انتخاب‌شده معتبر نیست."
            })

        methods = attrs.get(
            "contact_methods",
            [],
        )

        preferred = attrs.get(
            "preferred_contact",
            "",
        )

        if preferred and preferred not in methods:
            raise serializers.ValidationError({
                "preferred_contact":
                    "روش ترجیحی باید در روش‌های ارتباط انتخاب شده باشد."
            })

        return attrs


class PublicReceiptUploadSerializer(
    serializers.Serializer
):
    registration_code = serializers.CharField(
        max_length=20,
    )

    phone = serializers.CharField(
        max_length=30,
    )

    receipt = serializers.FileField()

    amount = serializers.DecimalField(
        max_digits=14,
        decimal_places=0,
        min_value=0,
        required=False,
        allow_null=True,
    )

    payment_date = serializers.DateField(
        required=False,
        allow_null=True,
    )

    def validate_phone(self, value):
        value = normalize_phone(value)

        if (
            len(value) != 11
            or not value.startswith("09")
        ):
            raise serializers.ValidationError(
                "شماره موبایل معتبر نیست."
            )

        return value

    def validate_receipt(self, file):
        if file.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "حجم رسید نباید بیشتر از ۵ مگابایت باشد."
            )

        allowed = {
            "image/jpeg",
            "image/png",
            "application/pdf",
        }

        if file.content_type not in allowed:
            raise serializers.ValidationError(
                "فقط JPG، PNG یا PDF مجاز است."
            )

        return file


def normalize_phone(value):
    translation = str.maketrans(
        "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
        "01234567890123456789",
    )

    value = str(value).translate(
        translation
    )

    value = "".join(
        char
        for char in value
        if char.isdigit() or char == "+"
    )

    if value.startswith("0098"):
        value = "0" + value[4:]

    elif value.startswith("+98"):
        value = "0" + value[3:]

    return value