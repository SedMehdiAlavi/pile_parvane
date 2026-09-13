from rest_framework import (
    filters,
    mixins,
    viewsets,
)
from rest_framework.permissions import (
    IsAuthenticated,
)

from core.api import (
    OrganizationScopedQuerysetMixin,
)
from crm.models import Child, Parent
from crm.permissions import (
    ChildPermission,
    ParentPermission,
)
from crm.serializers import (
    ChildSerializer,
    ParentSerializer,
)


class ParentViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = (
        Parent.objects
        .select_related("organization")
        .order_by("-created_at")
    )

    serializer_class = ParentSerializer

    permission_classes = [
        IsAuthenticated,
        ParentPermission,
    ]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "name",
        "phone",
        "phone2",
        "city",
    ]

    ordering_fields = [
        "id",
        "name",
        "created_at",
    ]


class ChildViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = (
        Child.objects
        .select_related(
            "organization",
            "parent",
        )
        .order_by("-created_at")
    )

    serializer_class = ChildSerializer

    permission_classes = [
        IsAuthenticated,
        ChildPermission,
    ]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "name",
        "parent__name",
        "parent__phone",
        "concern",
    ]

    ordering_fields = [
        "id",
        "name",
        "birth_date",
        "created_at",
    ]

    def get_queryset(self):
        queryset = super().get_queryset()

        parent_id = (
            self.request.query_params.get(
                "parent"
            )
        )

        if parent_id:
            queryset = queryset.filter(
                parent_id=parent_id
            )

        gender = (
            self.request.query_params.get(
                "gender"
            )
        )

        if gender:
            queryset = queryset.filter(
                gender=gender
            )

        return queryset