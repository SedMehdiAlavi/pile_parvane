from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from operations.models import Service
from organizations.models import Organization
from organizations.serializers import OrganizationSummarySerializer


class ServiceSerializer(serializers.ModelSerializer):
    organization = OrganizationSummarySerializer(
        read_only=True,
    )

    organization_id = serializers.PrimaryKeyRelatedField(
        source="organization",
        queryset=Organization.objects.filter(is_active=True),
        write_only=True,
        required=False,
    )

    class Meta:
        model = Service
        fields = (
            "id",
            "organization",
            "organization_id",
            "title",
            "description",
            "capacity",
            "is_active",
            "registration_open",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "is_active",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        attrs = super().validate(attrs)

        request = self.context["request"]
        actor = request.user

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
                    "مجموعهٔ خدمت قابل تغییر نیست."
                )
            })

        title = attrs.get(
            "title",
            getattr(self.instance, "title", None),
        )

        duplicate_query = Service.objects.filter(
            organization=organization,
            title=title,
        )

        if self.instance is not None:
            duplicate_query = duplicate_query.exclude(
                pk=self.instance.pk,
            )

        if duplicate_query.exists():
            raise serializers.ValidationError({
                "title": (
                    "خدمتی با این عنوان در مجموعه وجود دارد."
                )
            })

        return attrs

    def create(self, validated_data):
        service = Service(**validated_data)

        try:
            service.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc

        service.save()
        return service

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