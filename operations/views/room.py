from rest_framework import filters, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.api import OrganizationScopedQuerysetMixin
from operations.models import Room
from operations.permissions import RoomPermission
from operations.serializers import RoomSerializer


class RoomViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = (
        Room.objects
        .select_related("organization")
        .order_by("id")
    )
    serializer_class = RoomSerializer

    permission_classes = [
        IsAuthenticated,
        RoomPermission,
    ]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = ["title"]
    ordering_fields = [
        "id",
        "title",
        "capacity",
        "created_at",
    ]
    ordering = ["id"]

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params

        is_active = params.get("is_active")
        min_capacity = params.get("min_capacity")

        if is_active in {"true", "1"}:
            queryset = queryset.filter(is_active=True)
        elif is_active in {"false", "0"}:
            queryset = queryset.filter(is_active=False)

        if min_capacity:
            try:
                min_capacity = int(min_capacity)
            except (TypeError, ValueError) as exc:
                raise ValidationError({
                    "min_capacity": (
                        "حداقل ظرفیت باید عدد صحیح باشد."
                    )
                }) from exc

            if min_capacity < 1:
                raise ValidationError({
                    "min_capacity": (
                        "حداقل ظرفیت نمی‌تواند کمتر از یک باشد."
                    )
                })

            queryset = queryset.filter(
                capacity__gte=min_capacity,
            )

        return queryset

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        room = self.get_object()

        if not room.is_active:
            room.is_active = True
            room.save(
                update_fields=["is_active", "updated_at"],
            )

        return Response(
            self.get_serializer(room).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        room = self.get_object()

        if room.is_active:
            room.is_active = False
            room.save(
                update_fields=["is_active", "updated_at"],
            )

        return Response(
            self.get_serializer(room).data,
            status=status.HTTP_200_OK,
        )