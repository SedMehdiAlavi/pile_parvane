from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)
from rest_framework import serializers

from crm.models import (
    Child,
    Lead,
    Parent,
    Registration,
)
from operations.models import Service
from operations.serializers import (
    ServiceSummarySerializer,
)
from organizations.models import Organization
from organizations.serializers import (
    OrganizationSummarySerializer,
)
from scheduling.models import Program
from scheduling.serializers import (
    ProgramSummarySerializer,
)
from accounts.serializers import (
    UserSummarySerializer,
)

from .summary import (
    ChildSummarySerializer,
    LeadSummarySerializer,
    ParentSummarySerializer,
)


class RegistrationSerializer(
    serializers.ModelSerializer
):
    organization = OrganizationSummarySerializer(
        read_only=True,
    )

    organization_id = serializers.PrimaryKeyRelatedField(
        source="organization",
        queryset=Organization.objects.filter(
            is_active=True,
        ),
        write_only=True,
        required=False,
    )

    lead = LeadSummarySerializer(
        read_only=True,
    )

    lead_id = serializers.PrimaryKeyRelatedField(
        source="lead",
        queryset=Lead.objects.all(),
        write_only=True,
        required=False,
        allow_null=True,
    )

    parent = ParentSummarySerializer(
        read_only=True,
    )

    parent_id = serializers.PrimaryKeyRelatedField(
        source="parent",
        queryset=Parent.objects.all(),
        write_only=True,
    )

    child = ChildSummarySerializer(
        read_only=True,
    )

    child_id = serializers.PrimaryKeyRelatedField(
        source="child",
        queryset=Child.objects.all(),
        write_only=True,
    )

    service = ServiceSummarySerializer(
        read_only=True,
    )

    service_id = serializers.PrimaryKeyRelatedField(
        source="service",
        queryset=Service.objects.filter(
            is_active=True,
        ),
        write_only=True,
    )

    program = ProgramSummarySerializer(
        read_only=True,
    )

    program_id = serializers.PrimaryKeyRelatedField(
        source="program",
        queryset=Program.objects.all(),
        write_only=True,
        required=False,
        allow_null=True,
    )

    created_by = UserSummarySerializer(
        read_only=True,
    )

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    payment_status_display = serializers.CharField(
        source="get_payment_status_display",
        read_only=True,
    )

    class Meta:
        model = Registration

        fields = (
            "id",
            "code",
            "organization",
            "organization_id",
            "lead",
            "lead_id",
            "parent",
            "parent_id",
            "child",
            "child_id",
            "service",
            "service_id",
            "program",
            "program_id",
            "created_by",
            "status",
            "status_display",
            "payment_status",
            "payment_status_display",
            "receipt",
            "amount",
            "payment_date",
            "note",
            "confirmed_at",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "code",
            "created_by",
            "status",
            "payment_status",
            "receipt",
            "confirmed_at",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        actor = self.context["request"].user

        organization = attrs.get(
            "organization",
            getattr(
                self.instance,
                "organization",
                None,
            ),
        )

        if self.instance is None:
            if actor.is_superuser:
                if organization is None:
                    raise serializers.ValidationError({
                        "organization_id":
                            "انتخاب مجموعه الزامی است."
                    })
            else:
                organization = actor.organization
                attrs["organization"] = organization

        elif (
            "organization" in attrs
            and organization
            != self.instance.organization
        ):
            raise serializers.ValidationError({
                "organization_id":
                    "مجموعه ثبت‌نام قابل تغییر نیست."
            })

        parent = attrs.get(
            "parent",
            getattr(self.instance, "parent", None),
        )

        child = attrs.get(
            "child",
            getattr(self.instance, "child", None),
        )

        service = attrs.get(
            "service",
            getattr(self.instance, "service", None),
        )

        program = attrs.get(
            "program",
            getattr(self.instance, "program", None),
        )

        lead = attrs.get(
            "lead",
            getattr(self.instance, "lead", None),
        )

        if parent.organization_id != organization.id:
            raise serializers.ValidationError({
                "parent_id":
                    "والد متعلق به این مجموعه نیست."
            })

        if child.organization_id != organization.id:
            raise serializers.ValidationError({
                "child_id":
                    "کودک متعلق به این مجموعه نیست."
            })

        if child.parent_id != parent.id:
            raise serializers.ValidationError({
                "child_id":
                    "کودک متعلق به این والد نیست."
            })

        if service.organization_id != organization.id:
            raise serializers.ValidationError({
                "service_id":
                    "دسته‌بندی خدمات متعلق به این مجموعه نیست."
            })

        if program is not None:
            if program.organization_id != organization.id:
                raise serializers.ValidationError({
                    "program_id":
                        "خدمت متعلق به این مجموعه نیست."
                })

            if program.service_id != service.id:
                raise serializers.ValidationError({
                    "program_id":
                        "خدمت مربوط به این دسته‌بندی خدمات نیست."
                })

        if (
            lead is not None
            and lead.organization_id
            != organization.id
        ):
            raise serializers.ValidationError({
                "lead_id":
                    "لید متعلق به این مجموعه نیست."
            })

        # Avoid two in-progress/confirmed enrollments for the same
        # child in the same concrete program (including manual API calls).
        if self.instance is None and program is not None:
            existing = Registration.objects.filter(
                organization=organization,
                child=child,
                program=program,
                status__in=[
                    Registration.Status.PENDING_REVIEW,
                    Registration.Status.CONFIRMED,
                ],
            )
            if existing.exists():
                raise serializers.ValidationError({
                    "program_id": "این کودک قبلاً برای این خدمت ثبت‌نام شده است."
                })

        return attrs

    def create(self, validated_data):
        validated_data["created_by"] = (
            self.context["request"].user
        )

        instance = Registration(
            **validated_data
        )

        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc

        instance.save()

        return instance

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)

        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc

        instance.save()

        return instance


class RegistrationReceiptSerializer(
    serializers.Serializer
):
    receipt = serializers.FileField()

    amount = serializers.DecimalField(
        max_digits=14,
        decimal_places=0,
        required=False,
        allow_null=True,
    )

    payment_date = serializers.DateField(
        required=False,
        allow_null=True,
    )

    def validate_receipt(self, file):
        if file.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(
                "حجم فایل نباید بیشتر از ۵ مگابایت باشد."
            )

        allowed_types = {
            "image/jpeg",
            "image/png",
            "application/pdf",
        }

        if file.content_type not in allowed_types:
            raise serializers.ValidationError(
                "فقط JPG، PNG یا PDF مجاز است."
            )

        return file


class LeadConvertRegistrationSerializer(
    serializers.Serializer
):
    parent_name = serializers.CharField(
        max_length=200,
    )

    phone2 = serializers.CharField(
        max_length=11,
        required=False,
        allow_blank=True,
    )

    city = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
    )

    contact_methods = serializers.ListField(
        child=serializers.CharField(),
        required=False,
    )

    preferred_contact = serializers.CharField(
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

    child_birth_date = serializers.DateField()

    child_gender = serializers.ChoiceField(
        choices=Child.Gender.choices,
        required=False,
        allow_blank=True,
    )

    child_concern = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    service_id = serializers.PrimaryKeyRelatedField(
        source="service",
        queryset=Service.objects.filter(
            is_active=True,
        ),
        required=False,
    )

    program_id = serializers.PrimaryKeyRelatedField(
        source="program",
        queryset=Program.objects.all(),
        required=False,
        allow_null=True,
    )

    amount = serializers.DecimalField(
        max_digits=14,
        decimal_places=0,
        required=False,
        allow_null=True,
    )

    payment_date = serializers.DateField(
        required=False,
        allow_null=True,
    )

    note = serializers.CharField(
        required=False,
        allow_blank=True,
    )

    def validate(self, attrs):
        lead = self.context["lead"]

        service = attrs.get(
            "service",
            lead.interested_service,
        )

        if service is None:
            raise serializers.ValidationError({
                "service_id":
                    "دسته‌بندی خدمات ثبت‌نام مشخص نیست."
            })

        if (
            service.organization_id
            != lead.organization_id
        ):
            raise serializers.ValidationError({
                "service_id":
                    "دسته‌بندی خدمات متعلق به مجموعه لید نیست."
            })

        attrs["service"] = service

        program = attrs.get("program")

        if program is not None:
            if (
                program.organization_id
                != lead.organization_id
            ):
                raise serializers.ValidationError({
                    "program_id":
                        "خدمت متعلق به مجموعه لید نیست."
                })

            if program.service_id != service.id:
                raise serializers.ValidationError({
                    "program_id":
                        "خدمت مربوط به دسته‌بندی خدمات انتخاب‌شده نیست."
                })

        return attrs