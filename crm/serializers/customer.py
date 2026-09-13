from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)
from rest_framework import serializers

from crm.models import (
    CONTACT_METHODS,
    Child,
    Parent,
)
from organizations.models import Organization
from organizations.serializers import (
    OrganizationSummarySerializer,
)

from .summary import ParentSummarySerializer


class ParentSerializer(serializers.ModelSerializer):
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

    class Meta:
        model = Parent
        fields = (
            "id",
            "organization",
            "organization_id",
            "name",
            "phone",
            "phone2",
            "city",
            "contact_methods",
            "preferred_contact",
            "messenger_id",
            "note",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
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
                    "مجموعه والد قابل تغییر نیست."
            })

        phone = attrs.get(
            "phone",
            getattr(self.instance, "phone", None),
        )

        duplicate = Parent.objects.filter(
            organization=organization,
            phone=phone,
        )

        if self.instance:
            duplicate = duplicate.exclude(
                pk=self.instance.pk,
            )

        if duplicate.exists():
            raise serializers.ValidationError({
                "phone":
                    "والدی با این شماره وجود دارد."
            })

        return attrs

    def create(self, validated_data):
        instance = Parent(**validated_data)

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


class ChildSerializer(serializers.ModelSerializer):
    organization = OrganizationSummarySerializer(
        read_only=True,
    )

    parent = ParentSummarySerializer(
        read_only=True,
    )

    parent_id = serializers.PrimaryKeyRelatedField(
        source="parent",
        queryset=Parent.objects.all(),
        write_only=True,
    )

    gender_display = serializers.CharField(
        source="get_gender_display",
        read_only=True,
    )

    class Meta:
        model = Child
        fields = (
            "id",
            "organization",
            "parent",
            "parent_id",
            "name",
            "birth_date",
            "gender",
            "gender_display",
            "concern",
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "id",
            "organization",
            "created_at",
            "updated_at",
        )

    def validate(self, attrs):
        actor = self.context["request"].user

        parent = attrs.get(
            "parent",
            getattr(
                self.instance,
                "parent",
                None,
            ),
        )

        if (
            not actor.is_superuser
            and parent.organization_id
            != actor.organization_id
        ):
            raise serializers.ValidationError({
                "parent_id":
                    "والد متعلق به مجموعه شما نیست."
            })

        attrs["organization"] = parent.organization

        return attrs

    def create(self, validated_data):
        instance = Child(**validated_data)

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