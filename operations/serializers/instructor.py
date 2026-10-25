from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from accounts.models import User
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
    source_type = serializers.SerializerMethodField()
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    owner_organization_id = serializers.SerializerMethodField()
    membership = serializers.SerializerMethodField()

    class Meta:
        model = Instructor
        fields = (
            "id",
            "full_name",
            "mobile",
            "user_id",
            "source_type",
            "owner_organization_id",
            "is_active",
            "membership",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "is_active",
            "membership",
            "source_type",
            "user_id",
            "created_at",
            "updated_at",
        )

    def get_owner_organization_id(self, instructor):
        if instructor.external_organization_id:
            return instructor.external_organization_id
        if instructor.user_id:
            return instructor.user.organization_id
        request = self.context.get("request")
        requested_org = request.query_params.get("organization") if request else None
        if requested_org and instructor.organization_memberships.filter(
            organization_id=requested_org
        ).exists():
            return int(requested_org)
        membership = instructor.organization_memberships.first()
        return membership.organization_id if membership else None

    def get_source_type(self, instructor):
        if instructor.external_organization_id is not None:
            return "external"
        if instructor.user_id is not None:
            return "user"
        # Existing instructors created before this feature remain editable.
        return "legacy"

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
        if instance.user_id is not None:
            if any(field in validated_data for field in ("full_name", "mobile")):
                raise serializers.ValidationError({
                    "detail": "نام و شماره مربی عضو سامانه از حساب کاربری او خوانده می‌شود."
                })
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


class InstructorCreateSerializer(serializers.Serializer):
    source_type = serializers.ChoiceField(choices=[("user", "کاربر سایت"), ("external", "مربی خارج از سامانه")])
    user_id = serializers.PrimaryKeyRelatedField(
        source="user", queryset=User.objects.filter(is_active=True), required=False,
    )
    full_name = serializers.CharField(max_length=200, required=False)
    mobile = serializers.CharField(required=False, allow_blank=True, max_length=11)
    organization_id = serializers.PrimaryKeyRelatedField(
        source="organization", queryset=Organization.objects.filter(is_active=True),
        required=False, write_only=True,
    )

    def validate(self, attrs):
        actor = self.context["request"].user
        organization = attrs.get("organization")
        if actor.is_superuser:
            if organization is None:
                raise serializers.ValidationError({"organization_id": "انتخاب مجموعه الزامی است."})
        else:
            if organization is not None and organization != actor.organization:
                raise serializers.ValidationError({"organization_id": "انتخاب مجموعهٔ دیگر مجاز نیست."})
            organization = actor.organization
        attrs["organization"] = organization
        if attrs["source_type"] == "user":
            user = attrs.get("user")
            if user is None:
                raise serializers.ValidationError({"user_id": "انتخاب کاربر الزامی است."})
            if user.is_superuser or user.organization_id != organization.pk:
                raise serializers.ValidationError({"user_id": "کاربر باید عضو فعال همین مجموعه باشد."})
            if not actor.is_superuser and not actor.has_perm("operations.add_organizationinstructor"):
                raise serializers.ValidationError({"user_id": "مجوز ثبت همکاری رسمی با مجموعه را ندارید."})
            if Instructor.objects.filter(user=user).exists():
                raise serializers.ValidationError({"user_id": "این کاربر از قبل مربی ثبت شده است."})
        else:
            if not attrs.get("full_name", "").strip():
                raise serializers.ValidationError({"full_name": "نام و نام خانوادگی مربی الزامی است."})
            if attrs.get("user") is not None:
                raise serializers.ValidationError({"user_id": "برای مربی خارج از سامانه نباید کاربر انتخاب شود."})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        source_type = validated_data.pop("source_type")
        organization = validated_data.pop("organization")
        if source_type == "external":
            instructor = Instructor(
                external_organization=organization,
                full_name=validated_data["full_name"].strip(),
                mobile=validated_data.get("mobile") or None,
            )
            try:
                instructor.full_clean()
                instructor.save()
            except DjangoValidationError as exc:
                raise serializers.ValidationError(exc.message_dict) from exc
            self.created_membership = None
            return instructor

        user = validated_data["user"]
        instructor = Instructor.objects.filter(mobile=user.mobile).first()
        if instructor is not None and (instructor.user_id or instructor.external_organization_id):
            raise serializers.ValidationError({
                "user_id": "این شماره موبایل قبلاً برای مربی دیگری ثبت شده است."
            })
        if instructor is None:
            instructor = Instructor(user=user, full_name=user.get_full_name().strip() or user.username,
                                    mobile=user.mobile)
        else:
            instructor.user = user
            instructor.full_name = user.get_full_name().strip() or user.username
        if not instructor.is_active:
            raise serializers.ValidationError({"user_id": "این مربی غیرفعال است."})
        try:
            instructor.full_clean()
            instructor.save()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict) from exc
        membership, created = OrganizationInstructor.objects.get_or_create(
            organization=organization, instructor=instructor, defaults={"is_active": True}
        )
        if not created and not membership.is_active:
            membership.is_active = True
            membership.save(update_fields=["is_active", "updated_at"])
        self.created_membership = membership
        return instructor
