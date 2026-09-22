from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from crm.models import Child, FollowUp, Lead, Parent, Registration
from organizations.models import Organization
from organizations.serializers import OrganizationSummarySerializer
from crm.serializers.summary import (
    ChildSummarySerializer,
    LeadSummarySerializer,
    ParentSummarySerializer,
)


User = get_user_model()


class FollowUpSerializer(serializers.ModelSerializer):
    organization = OrganizationSummarySerializer(read_only=True)
    organization_id = serializers.PrimaryKeyRelatedField(
        source="organization",
        queryset=Organization.objects.filter(is_active=True),
        write_only=True,
        required=False,
    )
    assigned_to = UserSummarySerializer(read_only=True)
    created_by = UserSummarySerializer(read_only=True)
    completed_by = UserSummarySerializer(read_only=True)
    lead = LeadSummarySerializer(read_only=True)
    parent = ParentSummarySerializer(read_only=True)
    child = ChildSummarySerializer(read_only=True)

    assigned_to_id = serializers.PrimaryKeyRelatedField(
        source="assigned_to",
        queryset=User.objects.filter(is_active=True),
        write_only=True,
        required=False,
        allow_null=True,
    )
    lead_id = serializers.PrimaryKeyRelatedField(
        source="lead",
        queryset=Lead.objects.all(),
        write_only=True,
        required=False,
        allow_null=True,
    )
    registration_id = serializers.PrimaryKeyRelatedField(
        source="registration",
        queryset=Registration.objects.all(),
        write_only=True,
        required=False,
        allow_null=True,
    )
    parent_id = serializers.PrimaryKeyRelatedField(
        source="parent",
        queryset=Parent.objects.all(),
        write_only=True,
        required=False,
        allow_null=True,
    )
    child_id = serializers.PrimaryKeyRelatedField(
        source="child",
        queryset=Child.objects.all(),
        write_only=True,
        required=False,
        allow_null=True,
    )

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )
    priority_display = serializers.CharField(
        source="get_priority_display",
        read_only=True,
    )
    due_state = serializers.CharField(read_only=True)
    entity_type = serializers.CharField(read_only=True)
    entity_id = serializers.IntegerField(read_only=True)
    entity_label = serializers.CharField(read_only=True)

    class Meta:
        model = FollowUp
        fields = (
            "id",
            "organization",
            "organization_id",
            "title",
            "due_at",
            "assigned_to",
            "assigned_to_id",
            "created_by",
            "completed_by",
            "completed_at",
            "status",
            "status_display",
            "priority",
            "priority_display",
            "due_state",
            "note",
            "notify",
            "is_primary_for_lead",
            "entity_type",
            "entity_id",
            "entity_label",
            "lead",
            "lead_id",
            "registration_id",
            "parent",
            "parent_id",
            "child",
            "child_id",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "created_by",
            "completed_by",
            "completed_at",
            "status",
            "is_primary_for_lead",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        attrs = super().validate(attrs)
        actor = self.context["request"].user
        organization = attrs.get(
            "organization",
            self.instance.organization if self.instance is not None else None,
        )
        if self.instance is None and not actor.is_superuser:
            organization = actor.organization
            attrs["organization"] = organization
        elif (
            self.instance is not None
            and "organization" in attrs
            and attrs["organization"] != self.instance.organization
        ):
            raise serializers.ValidationError({
                "organization_id": "مجموعه پیگیری قابل تغییر نیست."
            })

        related_fields = ("lead", "registration", "parent", "child")
        effective = {}
        for field in related_fields:
            effective[field] = attrs.get(
                field,
                getattr(self.instance, field, None) if self.instance else None,
            )

        selected = [obj for obj in effective.values() if obj is not None]

        if (
            self.instance is not None
            and self.instance.is_primary_for_lead
            and effective["lead"] != self.instance.lead
        ):
            raise serializers.ValidationError({
                "lead_id": (
                    "پیگیری اصلی لید را نمی‌توان به پرونده دیگری منتقل کرد؛ "
                    "زمان پیگیری را از خود لید مدیریت کنید."
                )
            })

        if len(selected) > 1:
            raise serializers.ValidationError(
                "هر پیگیری فقط می‌تواند به یک پرونده مرتبط باشد."
            )

        if organization is None and selected:
            organization = selected[0].organization

        if organization is None:
            raise serializers.ValidationError({
                "organization": "مجموعه پیگیری مشخص نیست."
            })

        for obj in selected:
            if obj.organization_id != organization.id:
                raise serializers.ValidationError(
                    "پرونده مرتبط باید متعلق به مجموعه پیگیری باشد."
                )

        assignee = attrs.get(
            "assigned_to",
            getattr(self.instance, "assigned_to", None) if self.instance else None,
        )
        if (
            assignee is not None
            and not assignee.is_superuser
            and assignee.organization_id != organization.id
        ):
            raise serializers.ValidationError({
                "assigned_to_id": (
                    "مسئول پیگیری باید متعلق به همین مجموعه باشد."
                )
            })

        attrs["organization"] = organization
        return attrs

    def create(self, validated_data):
        actor = self.context["request"].user
        follow_up = FollowUp(
            created_by=actor,
            **validated_data,
        )
        try:
            follow_up.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict) from exc
        follow_up.save()
        return follow_up

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        try:
            instance.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict) from exc
        instance.save()
        return instance


class FollowUpCompleteSerializer(serializers.Serializer):
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=2000,
    )


class FollowUpReopenSerializer(serializers.Serializer):
    due_at = serializers.DateTimeField(required=False)
