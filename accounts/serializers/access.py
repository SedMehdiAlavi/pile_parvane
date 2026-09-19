from django.contrib.auth.models import (
    Group,
    Permission,
)
from rest_framework import serializers


ROLE_NAMES = {
    "organization_admin",
    "scheduler",
    "crm_operator",
    "viewer",
}

MANAGEABLE_APPS = {
    "accounts",
    "organizations",
    "operations",
    "scheduling",
    "crm",
    "messaging",
}


class UserAccessSerializer(
    serializers.Serializer
):
    roles = serializers.ListField(
        child=serializers.CharField(),
        required=True,
        allow_empty=False,
    )

    allowed_permissions = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        default=list,
    )

    denied_permissions = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        default=list,
    )

    def validate_roles(
        self,
        value,
    ):
        roles = set(value)

        invalid = (
            roles - ROLE_NAMES
        )

        if invalid:
            raise serializers.ValidationError(
                "یکی از نقش‌ها معتبر نیست."
            )

        return sorted(roles)

    def validate(self, attrs):
        actor = self.context["request"].user

        roles = set(
            attrs["roles"]
        )

        allowed = set(
            attrs["allowed_permissions"]
        )

        denied = set(
            attrs["denied_permissions"]
        )


        overlap = (
            allowed & denied
        )

        if overlap:
            raise serializers.ValidationError({
                "denied_permissions": (
                    "یک Permission نمی‌تواند "
                    "هم‌زمان Allow و Deny باشد."
                )
            })


        if (
            "organization_admin"
            in roles
            and not actor.is_superuser
            and not actor.groups.filter(
                name="organization_admin"
            ).exists()
        ):
            raise serializers.ValidationError({
                "roles":
                    "اجازه اعطای نقش مدیر مجموعه را ندارید."
            })


        permission_names = (
            allowed | denied
        )


        permissions = (
            Permission.objects
            .select_related(
                "content_type"
            )
            .filter(
                content_type__app_label__in=(
                    MANAGEABLE_APPS
                )
            )
        )


        by_name = {
            (
                f"{permission.content_type.app_label}."
                f"{permission.codename}"
            ): permission
            for permission in permissions
        }


        invalid_permissions = (
            permission_names
            - by_name.keys()
        )

        if invalid_permissions:
            raise serializers.ValidationError({
                "allowed_permissions":
                    "یکی از Permissionها معتبر نیست."
            })


        if not actor.is_superuser:
            actor_permissions = set(
                actor.get_all_permissions()
            )

            forbidden_grants = (
                allowed
                - actor_permissions
            )

            if forbidden_grants:
                raise serializers.ValidationError({
                    "allowed_permissions": (
                        "نمی‌توانید دسترسی‌ای را "
                        "اعطا کنید که خودتان ندارید."
                    )
                })


        attrs["_permission_objects"] = (
            by_name
        )

        return attrs