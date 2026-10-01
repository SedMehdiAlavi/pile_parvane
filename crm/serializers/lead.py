from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from crm.models import Lead
from operations.models import Service
from operations.serializers import ServiceSummarySerializer
from organizations.models import Organization
from organizations.serializers import OrganizationSummarySerializer
from crm.serializers.summary import (
    ChildSummarySerializer,
    ParentSummarySerializer,
)


User = get_user_model()


class LeadSerializer(serializers.ModelSerializer):
    organization = OrganizationSummarySerializer(
        read_only=True,
    )

    organization_id = serializers.PrimaryKeyRelatedField(
        source="organization",
        queryset=Organization.objects.filter(is_active=True),
        write_only=True,
        required=False,
    )

    interested_service = ServiceSummarySerializer(
        read_only=True,
    )

    interested_service_id = (
        serializers.PrimaryKeyRelatedField(
            source="interested_service",
            queryset=Service.objects.filter(is_active=True),
            write_only=True,
            required=False,
            allow_null=True,
        )
    )

    assigned_to = UserSummarySerializer(read_only=True)
    
    parent = ParentSummarySerializer(
        read_only=True,
    )

    child = ChildSummarySerializer(
        read_only=True,
    )

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    source_display = serializers.CharField(
        source="get_source_display",
        read_only=True,
    )

    class Meta:
        model = Lead
        fields = (
            "id",
            "organization",
            "organization_id",
            "interested_service",
            "interested_service_id",
            "assigned_to",
            "parent",
            "child",
            "full_name",
            "mobile",
            "status",
            "status_display",
            "source",
            "source_display",
            "next_follow_up_at",
            "subject",
            "needs",
            "tags",
            "next_action",
            "notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "assigned_to",
            "status",
            "next_follow_up_at",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        attrs = super().validate(attrs)
        actor = self.context["request"].user

        organization = attrs.get(
            "organization",
            getattr(self.instance, "organization", None),
        )

        if self.instance is None:
            if actor.is_superuser:
                if organization is None:
                    raise serializers.ValidationError({
                        "organization_id": (
                            "انتخاب مجموعه الزامی است."
                        )
                    })
            else:
                organization = actor.organization
                attrs["organization"] = organization

        elif (
            "organization" in attrs
            and attrs["organization"]
            != self.instance.organization
        ):
            raise serializers.ValidationError({
                "organization_id": (
                    "مجموعهٔ لید قابل تغییر نیست."
                )
            })

        service = attrs.get(
            "interested_service",
            getattr(
                self.instance,
                "interested_service",
                None,
            ),
        )

        if (
            service is not None
            and service.organization_id != organization.id
        ):
            raise serializers.ValidationError({
                "interested_service_id": (
                    "دسته‌بندی خدمات باید متعلق به مجموعهٔ لید باشد."
                )
            })

        mobile = attrs.get(
            "mobile",
            getattr(self.instance, "mobile", None),
        )

        duplicate_query = Lead.objects.filter(
            organization=organization,
            mobile=mobile,
        )

        if self.instance is not None:
            duplicate_query = duplicate_query.exclude(
                pk=self.instance.pk,
            )

        if duplicate_query.exists():
            raise serializers.ValidationError({
                "mobile": (
                    "لیدی با این شماره در مجموعه وجود دارد."
                )
            })

        return attrs

    def _normalize_string_list(self, value, field_name):
        if value is None:
            return []
        normalized = []
        seen = set()
        for item in value:
            item = str(item).strip()
            if not item:
                continue
            if item in seen:
                continue
            if len(item) > 100:
                raise serializers.ValidationError({
                    field_name: "طول هر مورد حداکثر ۱۰۰ نویسه است."
                })
            seen.add(item)
            normalized.append(item)
        if len(normalized) > 30:
            raise serializers.ValidationError({
                field_name: "حداکثر ۳۰ مورد قابل ثبت است."
            })
        return normalized

    def validate_needs(self, value):
        return self._normalize_string_list(value, "needs")

    def validate_tags(self, value):
        return self._normalize_string_list(value, "tags")

    def create(self, validated_data):
        lead = Lead(**validated_data)

        try:
            lead.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc

        lead.save()
        return lead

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


class LeadAssignSerializer(serializers.Serializer):
    assigned_to_id = serializers.PrimaryKeyRelatedField(
        source="assigned_to",
        queryset=User.objects.filter(
            is_active=True,
            is_superuser=False,
        ),
        allow_null=True,
    )

    def validate(self, attrs):
        assigned_to = attrs["assigned_to"]
        lead = self.context["lead"]

        if (
            assigned_to is not None
            and assigned_to.organization_id
            != lead.organization_id
        ):
            raise serializers.ValidationError({
                "assigned_to_id": (
                    "مسئول پیگیری باید متعلق به مجموعهٔ لید باشد."
                )
            })

        return attrs


class LeadStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=Lead.Status.choices,
    )


class LeadFollowUpSerializer(serializers.Serializer):
    next_follow_up_at = serializers.DateTimeField(
        allow_null=True,
    )
    title = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=250,
    )
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=2000,
    )
    priority = serializers.ChoiceField(
        choices=(
            ("normal", "عادی"),
            ("high", "مهم"),
            ("urgent", "فوری"),
        ),
        required=False,
    )

    def validate_next_follow_up_at(self, value):
        if value is not None and value <= timezone.now():
            raise serializers.ValidationError(
                "زمان پیگیری باید در آینده باشد."
            )

        return value