from rest_framework import viewsets
from rest_framework.permissions import (
    IsAuthenticated,
)
from rest_framework import generics


from core.api import (
    OrganizationScopedQuerysetMixin,
)

from messaging.models import (
    ReportDelivery,
    ReportSchedule,
)

from messaging.serializers import (
    ReportScheduleSerializer,
    ReportDeliverySerializer,
)

from messaging.permissions import (
    ReportSchedulePermission,
    ReportDeliveryPermission
)


class ReportScheduleViewSet(
    OrganizationScopedQuerysetMixin,
    viewsets.ModelViewSet,
):

    queryset = (
        ReportSchedule.objects
        .select_related(
            "organization",
            "target",
            "instructor",
            "created_by",
        )
        .order_by(
            "send_time"
        )
    )


    serializer_class = (
        ReportScheduleSerializer
    )


    permission_classes = [
        IsAuthenticated,
        ReportSchedulePermission,
    ]


    def get_queryset(
        self,
    ):

        queryset = super().get_queryset()


        user = self.request.user


        if (
            not user.is_superuser
        ):

            queryset = queryset.filter(
                organization_id=
                user.organization_id
            )


        return queryset



class ReportDeliveryListAPIView(
    OrganizationScopedQuerysetMixin,
    generics.ListAPIView,
):

    queryset = (
        ReportDelivery.objects
        .select_related(
            "target",
            "organization",
        )
        .order_by(
            "-created_at"
        )
    )


    serializer_class = (
        ReportDeliverySerializer
    )


    permission_classes = [
        IsAuthenticated,
        ReportDeliveryPermission
    ]


    def get_queryset(
        self,
    ):

        queryset = super().get_queryset()


        user = self.request.user


        if (
            not user.is_superuser
        ):

            queryset = queryset.filter(
                organization_id=
                user.organization_id
            )


        status = (
            self.request
            .query_params
            .get(
                "status"
            )
        )


        if status:

            queryset = queryset.filter(
                status=status
            )


        return queryset