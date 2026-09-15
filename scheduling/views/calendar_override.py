from django.shortcuts import get_object_or_404
from rest_framework import (
    mixins,
    viewsets,
)
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.api import OrganizationScopedQuerysetMixin
from organizations.models import Organization
from scheduling.models import CalendarOverride
from scheduling.permissions import (
    CalendarOverridePermission,
    CalendarSettingsPermission,
)
from scheduling.serializers import (
    CalendarOverrideSerializer,
    CalendarSettingsSerializer,
)


class CalendarOverrideViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = (
        CalendarOverride.objects
        .select_related(
            "organization",
            "created_by",
        )
        .order_by("-date")
    )

    serializer_class = (
        CalendarOverrideSerializer
    )

    permission_classes = [
        IsAuthenticated,
        CalendarOverridePermission,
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

        status_value = params.get(
            "status"
        )

        if status_value:
            queryset = queryset.filter(
                status=status_value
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


class CalendarSettingsAPIView(APIView):
    permission_classes = [
        IsAuthenticated,
        CalendarSettingsPermission,
    ]

    def get_organization(
        self,
        request,
    ):
        user = request.user

        if not user.is_superuser:
            return user.organization

        organization_id = (
            request.query_params.get(
                "organization"
            )
            or request.data.get(
                "organization_id"
            )
        )

        if not organization_id:
            raise ValidationError({
                "organization":
                    "انتخاب مجموعه الزامی است."
            })

        return get_object_or_404(
            Organization,
            pk=organization_id,
            is_active=True,
        )

    def get(
        self,
        request,
    ):
        organization = (
            self.get_organization(
                request
            )
        )

        return Response(
            CalendarSettingsSerializer(
                organization
            ).data
        )

    def patch(
        self,
        request,
    ):
        organization = (
            self.get_organization(
                request
            )
        )

        serializer = (
            CalendarSettingsSerializer(
                organization,
                data=request.data,
                partial=True,
            )
        )

        serializer.is_valid(
            raise_exception=True
        )

        serializer.save()

        return Response(
            serializer.data
        )