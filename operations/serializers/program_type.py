from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)
from django.db.models import Max
from rest_framework import serializers

from accounts.serializers import (
    UserSummarySerializer,
)
from operations.models import ProgramType
from organizations.models import Organization
from organizations.serializers import (
    OrganizationSummarySerializer,
)


class ProgramTypeSummarySerializer(
    serializers.ModelSerializer
):
    class Meta:
        model = ProgramType

        fields = (
            "id",
            "name",
            "is_active",
            "sort_order",
        )


class ProgramTypeSerializer(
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

    created_by = UserSummarySerializer(
        read_only=True,
    )

    class Meta:
        model = ProgramType

        fields = (
            "id",
            "organization",
            "organization_id",
            "name",
            "is_active",
            "sort_order",
            "archived_at",
            "created_by",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "sort_order",
            "archived_at",
            "created_by",
            "created_at",
            "updated_at",
        )

        validators = []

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


        name = attrs.get(
            "name",
            getattr(
                self.instance,
                "name",
                "",
            ),
        ).strip()


        duplicate = (
            ProgramType.objects
            .filter(
                organization=organization,
                name__iexact=name,
            )
        )


        if self.instance:
            duplicate = duplicate.exclude(
                pk=self.instance.pk
            )


        if duplicate.exists():
            raise serializers.ValidationError({
                "name":
                    "این نوع برنامه قبلاً ثبت شده است."
            })


        attrs["name"] = name

        return attrs

    def create(self, validated_data):
        organization = (
            validated_data[
                "organization"
            ]
        )

        max_order = (
            ProgramType.objects
            .filter(
                organization=organization
            )
            .aggregate(
                value=Max("sort_order")
            )["value"]
        )

        instance = ProgramType(
            created_by=(
                self.context[
                    "request"
                ].user
            ),
            sort_order=(
                (max_order or -1) + 1
            ),
            **validated_data,
        )

        try:
            instance.full_clean()

        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc

        instance.save()

        return instance

    def update(
        self,
        instance,
        validated_data,
    ):
        for field, value in (
            validated_data.items()
        ):
            setattr(
                instance,
                field,
                value,
            )

        try:
            instance.full_clean()

        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc

        instance.save()

        return instance


class ProgramTypeReorderSerializer(
    serializers.Serializer
):
    organization_id = (
        serializers.IntegerField(
            required=False,
            min_value=1,
        )
    )

    ordered_ids = serializers.ListField(
        child=serializers.IntegerField(
            min_value=1,
        ),
        allow_empty=False,
    )