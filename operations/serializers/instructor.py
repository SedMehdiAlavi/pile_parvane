from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from operations.models import (
    Instructor,
    OrganizationInstructor,
)
from organizations.models import Organization
from organizations.serializers import OrganizationSummarySerializer


class OrganizationInstructorSerializer(
    serializers.ModelSerializer
):
    organization = OrganizationSummarySerializer(
        read_only=True,
    )

    class Meta:
        model = OrganizationInstructor
        fields = (
            "id",
            "organization",
            "is_active",
            "created_at",
            "updated_at",
        )


class InstructorSerializer(serializers.ModelSerializer):
    membership = serializers.SerializerMethodField()

    class Meta:
        model = Instructor
        fields = (
            "id",
            "full_name",
            "mobile",
            "is_active",
            "membership",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "is_active",
            "membership",
            "created_at",
            "updated_at",
        )

    def get_membership(self, instructor):
        organization = self.context.get("organization")
        request = self.context.get("request")

        if organization is not None:
            organization_id = organization.id
        elif request and not request.user.is_superuser:
            organization_id = request.user.organization_id
        elif request:
            organization_id = request.query_params.get(
                "organization"
            )
        else:
            organization_id = None

        if not organization_id:
            return None

        prefetched = getattr(
            instructor,
            "selected_memberships",
            None,
        )

        if prefetched is not None:
            membership = next(iter(prefetched), None)
        else:
            membership = (
                instructor.organization_memberships
                .select_related("organization")
                .filter(organization_id=organization_id)
                .first()
            )

        if membership is None:
            return None

        return OrganizationInstructorSerializer(
            membership
        ).data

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


class InstructorCreateSerializer(serializers.ModelSerializer):
    organization_id = serializers.PrimaryKeyRelatedField(
        source="organization",
        queryset=Organization.objects.filter(is_active=True),
        write_only=True,
        required=False,
    )

    class Meta:
        model = Instructor
        fields = (
            "full_name",
            "mobile",
            "organization_id",
        )

    def validate(self, attrs):
        attrs = super().validate(attrs)
        actor = self.context["request"].user
        organization = attrs.get("organization")

        if actor.is_superuser:
            if organization is None:
                raise serializers.ValidationError({
                    "organization_id": (
                        "انتخاب مجموعه الزامی است."
                    )
                })
        else:
            if (
                organization is not None
                and organization != actor.organization
            ):
                raise serializers.ValidationError({
                    "organization_id": (
                        "انتخاب مجموعهٔ دیگر مجاز نیست."
                    )
                })

            attrs["organization"] = actor.organization

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        organization = validated_data.pop("organization")
        mobile = validated_data["mobile"]
        full_name = validated_data["full_name"]

        instructor, instructor_created = (
            Instructor.objects.get_or_create(
                mobile=mobile,
                defaults={
                    "full_name": full_name,
                },
            )
        )

        if not instructor.is_active:
            raise serializers.ValidationError({
                "mobile": (
                    "این مربی در سطح سیستم غیرفعال است."
                )
            })

        membership, membership_created = (
            OrganizationInstructor.objects.get_or_create(
                organization=organization,
                instructor=instructor,
                defaults={
                    "is_active": True,
                },
            )
        )

        if not membership_created:
            if membership.is_active:
                raise serializers.ValidationError({
                    "mobile": (
                        "این مربی قبلاً عضو مجموعه است."
                    )
                })

            membership.is_active = True
            membership.save(
                update_fields=["is_active", "updated_at"],
            )

        self.created_membership = membership
        self.instructor_created = instructor_created

        return instructor