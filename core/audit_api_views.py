from django.db.models import Q
from django.utils.dateparse import (
    parse_date,
)
from rest_framework import generics
from rest_framework.permissions import (
    IsAuthenticated,
)

from core.api import (
    DefaultPagination,
    OrganizationScopedQuerysetMixin,
)
from core.audit_serializers import (
    AuditLogSerializer,
    SecurityEventSerializer,
)
from core.models import (
    AuditLog,
    SecurityEvent,
)
from core.permissions import (
    CoreLogPermission,
)


class DateFilterMixin:
    def apply_date_filters(
        self,
        queryset,
    ):
        date_from = parse_date(
            self.request
            .query_params
            .get(
                "date_from",
                "",
            )
        )

        date_to = parse_date(
            self.request
            .query_params
            .get(
                "date_to",
                "",
            )
        )

        if date_from:
            queryset = queryset.filter(
                created_at__date__gte=(
                    date_from
                )
            )

        if date_to:
            queryset = queryset.filter(
                created_at__date__lte=(
                    date_to
                )
            )

        return queryset


class AuditLogListAPIView(
    DateFilterMixin,
    OrganizationScopedQuerysetMixin,
    generics.ListAPIView,
):
    queryset = (
        AuditLog.objects
        .select_related(
            "organization",
            "actor",
        )
        .order_by(
            "-created_at"
        )
    )

    serializer_class = (
        AuditLogSerializer
    )

    pagination_class = (
        DefaultPagination
    )

    permission_classes = [
        IsAuthenticated,
        CoreLogPermission,
    ]

    permission_required = (
        "core.view_auditlog"
    )

    def get_queryset(self):
        queryset = (
            super().get_queryset()
        )

        params = (
            self.request.query_params
        )


        if (
            self.request.user.is_superuser
            and params.get(
                "organization"
            )
        ):
            queryset = queryset.filter(
                organization_id=(
                    params[
                        "organization"
                    ]
                )
            )


        if params.get("actor"):
            queryset = queryset.filter(
                actor_id=params["actor"]
            )


        if params.get("action"):
            queryset = queryset.filter(
                action=params["action"]
            )


        if params.get("app_label"):
            queryset = queryset.filter(
                app_label=(
                    params["app_label"]
                )
            )


        if params.get("model_name"):
            queryset = queryset.filter(
                model_name=(
                    params["model_name"]
                )
            )


        if params.get("ip"):
            queryset = queryset.filter(
                ip_address=params["ip"]
            )


        query = (
            params.get("q", "")
            .strip()
        )

        if query:
            queryset = queryset.filter(
                Q(
                    object_repr__icontains=(
                        query
                    )
                )
                |
                Q(
                    message__icontains=(
                        query
                    )
                )
                |
                Q(
                    object_id__icontains=(
                        query
                    )
                )
                |
                Q(
                    actor__username__icontains=(
                        query
                    )
                )
            )


        return (
            self.apply_date_filters(
                queryset
            )
        )


class SecurityEventListAPIView(
    DateFilterMixin,
    OrganizationScopedQuerysetMixin,
    generics.ListAPIView,
):
    queryset = (
        SecurityEvent.objects
        .select_related(
            "organization",
            "actor",
            "target_user",
        )
        .order_by(
            "-created_at"
        )
    )

    serializer_class = (
        SecurityEventSerializer
    )

    pagination_class = (
        DefaultPagination
    )

    permission_classes = [
        IsAuthenticated,
        CoreLogPermission,
    ]

    permission_required = (
        "core.view_security_logs"
    )

    def get_queryset(self):
        queryset = (
            super().get_queryset()
        )

        params = (
            self.request.query_params
        )


        if (
            self.request.user.is_superuser
            and params.get(
                "organization"
            )
        ):
            queryset = queryset.filter(
                organization_id=(
                    params[
                        "organization"
                    ]
                )
            )


        if params.get("actor"):
            queryset = queryset.filter(
                actor_id=params["actor"]
            )


        if params.get(
            "target_user"
        ):
            queryset = queryset.filter(
                target_user_id=(
                    params[
                        "target_user"
                    ]
                )
            )


        if params.get(
            "event_type"
        ):
            queryset = queryset.filter(
                event_type=(
                    params[
                        "event_type"
                    ]
                )
            )


        if params.get("severity"):
            queryset = queryset.filter(
                severity=(
                    params["severity"]
                )
            )


        if params.get("ip"):
            queryset = queryset.filter(
                ip_address=params["ip"]
            )


        query = (
            params.get("q", "")
            .strip()
        )

        if query:
            queryset = queryset.filter(
                Q(
                    identifier__icontains=(
                        query
                    )
                )
                |
                Q(
                    message__icontains=(
                        query
                    )
                )
                |
                Q(
                    actor__username__icontains=(
                        query
                    )
                )
                |
                Q(
                    target_user__username__icontains=(
                        query
                    )
                )
            )


        return (
            self.apply_date_filters(
                queryset
            )
        )