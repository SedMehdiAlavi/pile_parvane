from rest_framework import serializers

from accounts.models import User
from organizations.serializers import OrganizationSummarySerializer


class MeSerializer(serializers.ModelSerializer):
    organization = OrganizationSummarySerializer(read_only=True)
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "mobile",
            "organization",
            "is_staff",
            "is_superuser",
            "permissions",
        )

    def get_permissions(self, user) -> list[str]:
        return sorted(user.get_all_permissions())