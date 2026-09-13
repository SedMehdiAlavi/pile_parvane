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
from crm.models import Attendance
from crm.permissions import AttendancePermission
from crm.serializers import (
    AttendanceSerializer,
    AttendanceUpdateSerializer,
)


class AttendanceViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    organization_lookup = (
        "registration__organization_id"
    )

    queryset = (
        Attendance.objects
        .select_related(
            "registration",
            "registration__organization",
            "child",
            "child__parent",
            "program",
            "session",
            "recorded_by",
        )
        .order_by(
            "session__starts_at",
            "child__name",
        )
    )

    permission_classes = [
        IsAuthenticated,
        AttendancePermission,
    ]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "child__name",
        "child__parent__name",
        "child__parent__phone",
        "program__title",
        "note",
    ]

    ordering_fields = [
        "session__starts_at",
        "child__name",
        "status",
        "updated_at",
    ]

    def get_serializer_class(self):
        if self.action in {
            "update",
            "partial_update",
        }:
            return AttendanceUpdateSerializer

        return AttendanceSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        params = self.request.query_params

        program = params.get("program")

        if program:
            queryset = queryset.filter(
                program_id=program,
            )

        session = params.get("session")

        if session:
            queryset = queryset.filter(
                session_id=session,
            )

        child = params.get("child")

        if child:
            queryset = queryset.filter(
                child_id=child,
            )

        status_value = params.get("status")

        if status_value:
            queryset = queryset.filter(
                status=status_value,
            )

        session_status = params.get(
            "session_status"
        )

        if session_status:
            queryset = queryset.filter(
                session__status=session_status,
            )

        return queryset