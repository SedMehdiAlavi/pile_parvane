from django.utils import timezone
from rest_framework import filters, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)

from core.api import OrganizationScopedQuerysetMixin
from crm.models import Lead
from crm.permissions import LeadPermission
from crm.serializers import (
    LeadAssignSerializer,
    LeadFollowUpSerializer,
    LeadSerializer,
    LeadStatusSerializer,
    LeadConvertRegistrationSerializer,
    RegistrationSerializer,
)

from crm.services import (
    convert_lead_to_registration,
)


class LeadViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = (
        Lead.objects
        .select_related(
            "organization",
            "interested_service",
            "assigned_to",
        )
        .order_by("-created_at")
    )

    serializer_class = LeadSerializer

    permission_classes = [
        IsAuthenticated,
        LeadPermission,
    ]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "full_name",
        "mobile",
        "notes",
    ]

    ordering_fields = [
        "id",
        "full_name",
        "status",
        "next_follow_up_at",
        "created_at",
    ]

    ordering = ["-created_at"]

    def get_serializer_class(self):
        serializer_map = {
            "assign": LeadAssignSerializer,
            "change_status": LeadStatusSerializer,
            "schedule_follow_up": (
                LeadFollowUpSerializer
            ),
            "convert_to_registration":
                LeadConvertRegistrationSerializer,
        }

        return serializer_map.get(
            self.action,
            LeadSerializer,
        )

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params

        status_value = params.get("status")
        source = params.get("source")
        follow_up = params.get("follow_up")

        assigned_to = self._integer_param(
            "assigned_to"
        )
        interested_service = self._integer_param(
            "interested_service"
        )

        if status_value:
            valid_statuses = {
                value for value, _ in Lead.Status.choices
            }

            if status_value not in valid_statuses:
                raise ValidationError({
                    "status": "وضعیت لید معتبر نیست."
                })

            queryset = queryset.filter(
                status=status_value
            )

        if source:
            valid_sources = {
                value for value, _ in Lead.Source.choices
            }

            if source not in valid_sources:
                raise ValidationError({
                    "source": "منبع لید معتبر نیست."
                })

            queryset = queryset.filter(source=source)

        if assigned_to:
            queryset = queryset.filter(
                assigned_to_id=assigned_to
            )

        if interested_service:
            queryset = queryset.filter(
                interested_service_id=interested_service
            )

        closed_statuses = [
            Lead.Status.CONVERTED,
            Lead.Status.LOST,
        ]

        if follow_up == "due":
            queryset = queryset.filter(
                next_follow_up_at__lte=timezone.now(),
            ).exclude(status__in=closed_statuses)

        elif follow_up == "upcoming":
            queryset = queryset.filter(
                next_follow_up_at__gt=timezone.now(),
            ).exclude(status__in=closed_statuses)

        elif follow_up == "none":
            queryset = queryset.filter(
                next_follow_up_at__isnull=True
            )

        elif follow_up:
            raise ValidationError({
                "follow_up": (
                    "مقدار باید due، upcoming یا none باشد."
                )
            })

        return queryset

    def _integer_param(self, name):
        value = self.request.query_params.get(name)

        if not value:
            return None

        try:
            value = int(value)
        except (TypeError, ValueError) as exc:
            raise ValidationError({
                name: "این مقدار باید عدد صحیح باشد."
            }) from exc

        if value < 1:
            raise ValidationError({
                name: "شناسه باید بزرگ‌تر از صفر باشد."
            })

        return value

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        lead = self.get_object()

        serializer = self.get_serializer(
            data=request.data,
            context={
                **self.get_serializer_context(),
                "lead": lead,
            },
        )
        serializer.is_valid(raise_exception=True)

        lead.assigned_to = (
            serializer.validated_data["assigned_to"]
        )
        lead.full_clean()
        lead.save()

        return Response(
            LeadSerializer(
                lead,
                context=self.get_serializer_context(),
            ).data
        )

    @action(
        detail=True,
        methods=["post"],
        url_path="change-status",
    )
    def change_status(self, request, pk=None):
        lead = self.get_object()

        serializer = self.get_serializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        lead.status = serializer.validated_data["status"]
        lead.save(
            update_fields=["status", "updated_at"],
        )

        return Response(
            LeadSerializer(
                lead,
                context=self.get_serializer_context(),
            ).data
        )

    @action(
        detail=True,
        methods=["post"],
        url_path="schedule-follow-up",
    )
    def schedule_follow_up(self, request, pk=None):
        lead = self.get_object()

        serializer = self.get_serializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        lead.next_follow_up_at = (
            serializer.validated_data[
                "next_follow_up_at"
            ]
        )
        lead.save(
            update_fields=[
                "next_follow_up_at",
                "updated_at",
            ]
        )

        return Response(
            LeadSerializer(
                lead,
                context=self.get_serializer_context(),
            ).data,
            status=status.HTTP_200_OK,
        )
        
    @action(
        detail=True,
        methods=["post"],
        url_path="convert-to-registration",
    )
    def convert_to_registration(
        self,
        request,
        pk=None,
    ):
        lead = self.get_object()

        serializer = self.get_serializer(
            data=request.data,
            context={
                **self.get_serializer_context(),
                "lead": lead,
            },
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            registration, created = (
                convert_lead_to_registration(
                    lead_id=lead.id,
                    actor=request.user,
                    data=serializer.validated_data,
                )
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                exc.message_dict
            ) from exc

        return Response(
            {
                "created": created,
                "registration":
                    RegistrationSerializer(
                        registration,
                        context=(
                            self.get_serializer_context()
                        ),
                    ).data,
            },
            status=(
                status.HTTP_201_CREATED
                if created
                else status.HTTP_200_OK
            ),
        )