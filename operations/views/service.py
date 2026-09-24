from rest_framework import filters, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.api import OrganizationScopedQuerysetMixin
from operations.models import Service
from operations.permissions import ServicePermission
from operations.serializers import ServiceSerializer
from operations.services.service_lifecycle import deactivate_service


class ServiceViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = (
        Service.objects
        .select_related("organization", "program_type")
        .prefetch_related("rooms", "schedules")
        .order_by("id")
    )
    serializer_class = ServiceSerializer

    permission_classes = [
        IsAuthenticated,
        ServicePermission,
    ]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = [
        "title",
        "description",
    ]
    ordering_fields = [
        "id",
        "title",
        "capacity",
        "created_at",
    ]
    ordering = ["id"]

    def get_queryset(self):
        queryset = super().get_queryset()
        is_active = self.request.query_params.get(
            "is_active"
        )

        if is_active in {"true", "1"}:
            queryset = queryset.filter(is_active=True)
        elif is_active in {"false", "0"}:
            queryset = queryset.filter(is_active=False)

        return queryset

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        service = self.get_object()

        if not service.is_active:
            service.is_active = True
            service.save(
                update_fields=["is_active", "updated_at"],
            )

        return Response(
            self.get_serializer(service).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        service = self.get_object()

        if not service.is_active:
            return Response(
                {
                    "service": self.get_serializer(service).data,
                    "cancelled_program_count": 0,
                    "cancelled_session_count": 0,
                },
                status=status.HTTP_200_OK,
            )

        result = deactivate_service(
            service=service,
            actor=request.user,
        )

        return Response(
            {
                "service": self.get_serializer(result["service"]).data,
                "cancelled_program_count": result["cancelled_program_count"],
                "cancelled_session_count": result["cancelled_session_count"],
            },
            status=status.HTTP_200_OK,
        )
