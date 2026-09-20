from django.db import transaction
from rest_framework import serializers

from messaging.models import BaleTarget
from organizations.models import Organization
from organizations.serializers import (
    OrganizationSummarySerializer,
)


class BaleTargetSerializer(
    serializers.ModelSerializer
):
    organization = (
        OrganizationSummarySerializer(
            read_only=True,
        )
    )

    organization_id = (
        serializers.PrimaryKeyRelatedField(
            source="organization",
            queryset=(
                Organization.objects
                .filter(is_active=True)
            ),
            write_only=True,
            required=False,
        )
    )

    class Meta:
        model = BaleTarget

        fields = (
            "id",
            "organization",
            "organization_id",
            "title",
            "chat_id",
            "is_default",
            "is_active",
            "created_by",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "created_by",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        actor = self.context[
            "request"
        ].user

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
                organization = (
                    actor.organization
                )

                attrs["organization"] = (
                    organization
                )

        elif (
            "organization" in attrs
            and organization
            != self.instance.organization
        ):
            raise serializers.ValidationError({
                "organization_id":
                    "مجموعه قابل تغییر نیست."
            })

        return attrs

    @transaction.atomic
    def create(
        self,
        validated_data,
    ):
        actor = self.context[
            "request"
        ].user

        if validated_data.get(
            "is_default"
        ):
            BaleTarget.objects.filter(
                organization=(
                    validated_data[
                        "organization"
                    ]
                ),
                is_default=True,
            ).update(
                is_default=False
            )

        instance = BaleTarget(
            created_by=actor,
            **validated_data,
        )

        instance.full_clean()
        instance.save()

        return instance

    @transaction.atomic
    def update(
        self,
        instance,
        validated_data,
    ):
        if validated_data.get(
            "is_default"
        ):
            BaleTarget.objects.filter(
                organization=(
                    instance.organization
                ),
                is_default=True,
            ).exclude(
                pk=instance.pk
            ).update(
                is_default=False
            )

        for field, value in (
            validated_data.items()
        ):
            setattr(
                instance,
                field,
                value,
            )

        instance.full_clean()
        instance.save()

        return instance