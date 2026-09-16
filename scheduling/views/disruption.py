from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)
from rest_framework import (
    filters,
    mixins,
    status,
    viewsets,
)
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.api import OrganizationScopedQuerysetMixin
from scheduling.models import Disruption
from scheduling.permissions import (
    DisruptionPermission,
)
from scheduling.serializers import (
    DisruptionCreateSerializer,
    DisruptionSerializer,
)
from scheduling.services import (
    create_disruption,
    resolve_disruption,
)


class DisruptionViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = (
        Disruption.objects
        .select_related(
            "organization",
            "created_by",
            "follow_up_by",
            "resolved_by",
        )
        .prefetch_related(
            "rooms",
            "instructors",
            "affected_sessions",
        )
        .order_by(
            "-starts_at"
        )
    )

    permission_classes = [
        IsAuthenticated,
        DisruptionPermission,
    ]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "reason",
    ]

    ordering_fields = [
        "starts_at",
        "ends_at",
        "reported_at",
        "created_at",
    ]

    def get_serializer_class(self):
        if self.action == "create":
            return (
                DisruptionCreateSerializer
            )

        return DisruptionSerializer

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

        disruption_type = params.get(
            "disruption_type"
        )

        if disruption_type:
            queryset = queryset.filter(
                disruption_type=(
                    disruption_type
                )
            )

        status_value = params.get(
            "status"
        )

        if status_value:
            queryset = queryset.filter(
                status=status_value
            )

        return queryset

    def create(
        self,
        request,
        *args,
        **kwargs,
    ):
        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        data = serializer.validated_data

        try:
            disruption = create_disruption(
                organization=(
                    data["organization"]
                ),
                disruption_type=(
                    data[
                        "disruption_type"
                    ]
                ),
                scope=data["scope"],
                starts_at=(
                    data["starts_at"]
                ),
                ends_at=data["ends_at"],
                reason=data["reason"],
                actor=request.user,
                affects_all=data.get(
                    "affects_all",
                    False,
                ),
                room_ids=data.get(
                    "room_ids",
                    [],
                ),
                instructor_ids=data.get(
                    "instructor_ids",
                    [],
                ),
                session_ids=data.get(
                    "session_ids",
                    [],
                ),
                follow_up_by=data.get(
                    "follow_up_by"
                ),
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                exc.message_dict
            ) from exc


        return Response(
            DisruptionSerializer(
                disruption,
                context={
                    "request": request,
                },
            ).data,
            status=(
                status.HTTP_201_CREATED
            ),
        )

    @action(
        detail=True,
        methods=["post"],
    )
    def resolve(
        self,
        request,
        pk=None,
    ):
        disruption = self.get_object()

        try:
            disruption = (
                resolve_disruption(
                    disruption_id=(
                        disruption.id
                    ),
                    actor=request.user,
                )
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                exc.message_dict
            ) from exc


        return Response(
            DisruptionSerializer(
                disruption,
                context={
                    "request": request,
                },
            ).data
        )