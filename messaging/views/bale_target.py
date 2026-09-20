from rest_framework import viewsets
from rest_framework.permissions import (
    IsAuthenticated,
)

from core.api import (
    OrganizationScopedQuerysetMixin,
)
from messaging.models import BaleTarget
from messaging.permissions import (
    BaleTargetPermission,
)
from messaging.serializers import (
    BaleTargetSerializer,
)


class BaleTargetViewSet(
    OrganizationScopedQuerysetMixin,
    viewsets.ModelViewSet,
):
    queryset = (
        BaleTarget.objects
        .select_related(
            "organization",
            "created_by",
        )
        .order_by(
            "-is_default",
            "title",
        )
    )

    serializer_class = (
        BaleTargetSerializer
    )

    permission_classes = [
        IsAuthenticated,
        BaleTargetPermission,
    ]

    def get_queryset(self):
        queryset = super().get_queryset()

        if (
            self.request.user.is_superuser
            and self.request.query_params.get(
                "organization"
            )
        ):
            queryset = queryset.filter(
                organization_id=(
                    self.request
                    .query_params[
                        "organization"
                    ]
                )
            )

        active = (
            self.request.query_params
            .get("is_active")
        )

        if active == "true":
            queryset = queryset.filter(
                is_active=True
            )

        elif active == "false":
            queryset = queryset.filter(
                is_active=False
            )

        return queryset