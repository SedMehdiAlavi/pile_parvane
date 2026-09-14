from rest_framework import (
    filters,
    mixins,
    viewsets,
)
from rest_framework.permissions import IsAuthenticated

from core.api import OrganizationScopedQuerysetMixin
from scheduling.models import InstructorUnavailability
from scheduling.permissions import (
    InstructorUnavailabilityPermission,
)
from scheduling.serializers import (
    InstructorUnavailabilitySerializer,
)


class InstructorUnavailabilityViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = (
        InstructorUnavailability.objects
        .select_related(
            "organization",
            "instructor",
            "created_by",
        )
        .order_by(
            "-date",
            "start_time",
        )
    )

    serializer_class = (
        InstructorUnavailabilitySerializer
    )

    permission_classes = [
        IsAuthenticated,
        InstructorUnavailabilityPermission,
    ]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "instructor__full_name",
        "instructor__mobile",
        "note",
    ]

    ordering_fields = [
        "date",
        "start_time",
        "end_time",
        "created_at",
    ]

    def get_queryset(self):
        queryset = super().get_queryset()

        params = self.request.query_params

        if (
            self.request.user.is_superuser
            and params.get("organization")
        ):
            queryset = queryset.filter(
                organization_id=params[
                    "organization"
                ]
            )

        instructor = params.get(
            "instructor"
        )

        if instructor:
            queryset = queryset.filter(
                instructor_id=instructor
            )

        repeat_mode = params.get(
            "repeat_mode"
        )

        if repeat_mode:
            queryset = queryset.filter(
                repeat_mode=repeat_mode
            )

        date_from = params.get(
            "date_from"
        )

        if date_from:
            queryset = queryset.filter(
                date__gte=date_from
            )

        date_to = params.get(
            "date_to"
        )

        if date_to:
            queryset = queryset.filter(
                date__lte=date_to
            )

        return queryset