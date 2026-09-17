from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from accounts.models import User
from organizations.models import Organization
from organizations.serializers import OrganizationSummarySerializer


class UserSerializer(serializers.ModelSerializer):
    organization = OrganizationSummarySerializer(read_only=True)

    organization_id = serializers.PrimaryKeyRelatedField(
        source="organization",
        queryset=Organization.objects.filter(is_active=True),
        write_only=True,
        required=False,
    )

    password = serializers.CharField(
        write_only=True,
        required=False,
        trim_whitespace=False,
    )

    groups = serializers.SlugRelatedField(
        many=True,
        read_only=True,
        slug_field="name",
    )

    permissions = serializers.SerializerMethodField()
    
    direct_permissions = (
        serializers.SerializerMethodField()
    )

    denied_permissions = (
        serializers.SerializerMethodField()
    )

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "mobile",
            "bale_chat_id",
            "organization",
            "organization_id",
            "password",
            "groups",
            "permissions",
            "direct_permissions",
            "denied_permissions",
            "is_active",
            "is_staff",
            "is_superuser",
            "last_login",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "is_active",
            "is_staff",
            "is_superuser",
            "last_login",
            "created_at",
            "updated_at",
        )

    def get_permissions(self, user) -> list[str]:
        return sorted(user.get_all_permissions())

    def validate(self, attrs):
        attrs = super().validate(attrs)

        actor = self.context["request"].user
        organization = attrs.get(
            "organization",
            getattr(self.instance, "organization", None),
        )
        password = attrs.get("password")

        if self.instance is None:
            if not password:
                raise serializers.ValidationError({
                    "password": "رمز عبور الزامی است."
                })

            if actor.is_superuser:
                if organization is None:
                    raise serializers.ValidationError({
                        "organization_id": "انتخاب مجموعه الزامی است."
                    })
            else:
                attrs["organization"] = actor.organization

        else:
            if (
                "organization" in attrs
                and attrs["organization"] != self.instance.organization
            ):
                raise serializers.ValidationError({
                    "organization_id": (
                        "مجموعهٔ کاربر پس از ایجاد قابل تغییر نیست."
                    )
                })

            if password:
                raise serializers.ValidationError({
                    "password": (
                        "برای تغییر رمز عبور از endpoint مخصوص استفاده کنید."
                    )
                })

        if (
            not actor.is_superuser
            and organization is not None
            and organization != actor.organization
        ):
            raise serializers.ValidationError({
                "organization_id": (
                    "نمی‌توانید برای مجموعهٔ دیگری کاربر ایجاد کنید."
                )
            })

        if password:
            candidate = User(
                username=attrs.get("username", ""),
                email=attrs.get("email", ""),
                mobile=attrs.get("mobile", ""),
                first_name=attrs.get("first_name", ""),
                last_name=attrs.get("last_name", ""),
                organization=attrs.get("organization"),
            )

            try:
                validate_password(password, user=candidate)
            except DjangoValidationError as exc:
                raise serializers.ValidationError({
                    "password": list(exc.messages)
                }) from exc

        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)

        try:
            user.full_clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc

        user.save()
        return user

    def update(self, instance, validated_data):
        validated_data.pop("password", None)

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
    
    def get_direct_permissions(
        self,
        user,
    ):
        return sorted(
            f"{app_label}.{codename}"
            for app_label, codename
            in (
                user.user_permissions
                .values_list(
                    "content_type__app_label",
                    "codename",
                )
            )
        )


    def get_denied_permissions(
        self,
        user,
    ):
        return sorted(
            f"{app_label}.{codename}"
            for app_label, codename
            in (
                user.denied_permissions
                .values_list(
                    "content_type__app_label",
                    "codename",
                )
            )
        )