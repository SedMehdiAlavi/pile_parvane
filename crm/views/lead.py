from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework import filters, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.api import OrganizationScopedQuerysetMixin
from crm.models import FollowUp, Lead, LeadAction
from crm.permissions import LeadPermission
from crm.serializers import (
    LeadActionCreateSerializer,
    LeadActionSerializer,
    LeadAssignSerializer,
    LeadConvertRegistrationSerializer,
    LeadFollowUpSerializer,
    LeadSerializer,
    LeadStatusSerializer,
    RegistrationSerializer,
)
from crm.services import (
    complete_open_lead_followups,
    convert_lead_to_registration,
    record_lead_action,
    schedule_primary_lead_follow_up,
    summarize_lead_changes,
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
            "parent",
            "child",
        )
        .order_by("-created_at")
    )

    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated, LeadPermission]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = [
        "full_name",
        "mobile",
        "subject",
        "needs",
        "tags",
        "notes",
        "next_action",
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
            "schedule_follow_up": LeadFollowUpSerializer,
            "convert_to_registration": LeadConvertRegistrationSerializer,
            "add_action": LeadActionCreateSerializer,
        }
        return serializer_map.get(self.action, LeadSerializer)

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params

        status_value = params.get("status")
        source = params.get("source")
        follow_up = params.get("follow_up")
        assigned_to = self._integer_param("assigned_to")
        interested_service = self._integer_param("interested_service")

        if status_value:
            valid_statuses = {value for value, _ in Lead.Status.choices}
            if status_value not in valid_statuses:
                raise ValidationError({"status": "وضعیت لید معتبر نیست."})
            queryset = queryset.filter(status=status_value)

        if source:
            valid_sources = {value for value, _ in Lead.Source.choices}
            if source not in valid_sources:
                raise ValidationError({"source": "منبع لید معتبر نیست."})
            queryset = queryset.filter(source=source)

        if assigned_to:
            queryset = queryset.filter(assigned_to_id=assigned_to)
        if interested_service:
            queryset = queryset.filter(interested_service_id=interested_service)

        closed_statuses = [Lead.Status.CONVERTED, Lead.Status.LOST]
        if follow_up == "due":
            queryset = queryset.filter(
                next_follow_up_at__lte=timezone.now(),
            ).exclude(status__in=closed_statuses)
        elif follow_up == "upcoming":
            queryset = queryset.filter(
                next_follow_up_at__gt=timezone.now(),
            ).exclude(status__in=closed_statuses)
        elif follow_up == "none":
            queryset = queryset.filter(next_follow_up_at__isnull=True)
        elif follow_up:
            raise ValidationError({
                "follow_up": "مقدار باید due، upcoming یا none باشد."
            })

        return queryset

    def _integer_param(self, name):
        value = self.request.query_params.get(name)
        if not value:
            return None
        try:
            value = int(value)
        except (TypeError, ValueError) as exc:
            raise ValidationError({name: "این مقدار باید عدد صحیح باشد."}) from exc
        if value < 1:
            raise ValidationError({name: "شناسه باید بزرگ‌تر از صفر باشد."})
        return value

    @transaction.atomic
    def perform_create(self, serializer):
        lead = serializer.save()
        record_lead_action(
            lead=lead,
            action_type=LeadAction.Type.CREATED,
            actor=self.request.user,
            description=lead.subject or lead.notes or "لید ایجاد شد.",
            result=lead.get_status_display(),
            next_action=lead.next_action,
        )

    @transaction.atomic
    def perform_update(self, serializer):
        instance = serializer.instance
        before = {
            "full_name": instance.full_name,
            "mobile": instance.mobile,
            "source": instance.source,
            "subject": instance.subject,
            "needs": list(instance.needs or []),
            "tags": list(instance.tags or []),
            "next_action": instance.next_action,
            "notes": instance.notes,
            "interested_service_id": instance.interested_service_id,
        }
        lead = serializer.save()
        description, metadata = summarize_lead_changes(before, lead)
        if description:
            record_lead_action(
                lead=lead,
                action_type=LeadAction.Type.UPDATED,
                actor=self.request.user,
                description=f"ویرایش: {description}",
                result=lead.get_status_display(),
                next_action=lead.next_action,
                metadata=metadata,
            )

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def assign(self, request, pk=None):
        lead = self.get_object()
        old_assignee = lead.assigned_to
        serializer = self.get_serializer(
            data=request.data,
            context={**self.get_serializer_context(), "lead": lead},
        )
        serializer.is_valid(raise_exception=True)
        lead.assigned_to = serializer.validated_data["assigned_to"]
        lead.full_clean()
        lead.save(update_fields=["assigned_to", "updated_at"])
        FollowUp.objects.filter(
            lead=lead,
            is_primary_for_lead=True,
            status=FollowUp.Status.OPEN,
        ).update(assigned_to=lead.assigned_to, updated_at=timezone.now())

        old_name = old_assignee.get_full_name() or old_assignee.username if old_assignee else "بدون مسئول"
        new_name = lead.assigned_to.get_full_name() or lead.assigned_to.username if lead.assigned_to else "بدون مسئول"
        record_lead_action(
            lead=lead,
            action_type=LeadAction.Type.ASSIGNED,
            actor=request.user,
            description=f"مسئول پیگیری از «{old_name}» به «{new_name}» تغییر کرد.",
            result=new_name,
        )

        return Response(LeadSerializer(lead, context=self.get_serializer_context()).data)

    @action(detail=True, methods=["post"], url_path="change-status")
    @transaction.atomic
    def change_status(self, request, pk=None):
        lead = self.get_object()
        old_status = lead.status
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lead.status = serializer.validated_data["status"]
        lead.save(update_fields=["status", "updated_at"])

        if old_status != lead.status:
            old_label = dict(Lead.Status.choices).get(old_status, old_status)
            record_lead_action(
                lead=lead,
                action_type=LeadAction.Type.STATUS_CHANGED,
                actor=request.user,
                description=(
                    f"وضعیت از «{old_label}» به «{lead.get_status_display()}» تغییر کرد."
                ),
                result=lead.get_status_display(),
            )
            if lead.status in {Lead.Status.CONVERTED, Lead.Status.LOST}:
                complete_open_lead_followups(
                    lead=lead,
                    actor=request.user,
                    reason=(
                        "پیگیری به دلیل بسته‌شدن وضعیت لید انجام‌شده تلقی شد."
                    ),
                )
                lead.refresh_from_db()

        return Response(LeadSerializer(lead, context=self.get_serializer_context()).data)

    @action(detail=True, methods=["post"], url_path="schedule-follow-up")
    @transaction.atomic
    def schedule_follow_up(self, request, pk=None):
        lead = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if (
            data["next_follow_up_at"] is not None
            and lead.status in {Lead.Status.CONVERTED, Lead.Status.LOST}
        ):
            raise ValidationError({
                "next_follow_up_at": "برای لید بسته‌شده نمی‌توان پیگیری جدید تعیین کرد."
            })
        schedule_primary_lead_follow_up(
            lead=lead,
            due_at=data["next_follow_up_at"],
            actor=request.user,
            title=data.get("title", ""),
            note=data.get("note", ""),
            priority=(
                data.get("priority")
                or (
                    FollowUp.Priority.HIGH
                    if "اولویت بالا" in (lead.tags or [])
                    else FollowUp.Priority.NORMAL
                )
            ),
        )
        lead.refresh_from_db()
        return Response(
            LeadSerializer(lead, context=self.get_serializer_context()).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        lead = self.get_object()
        rows = lead.actions.select_related("actor", "follow_up").all()[:200]
        return Response(
            LeadActionSerializer(rows, many=True, context=self.get_serializer_context()).data
        )

    @action(detail=True, methods=["post"], url_path="actions")
    @transaction.atomic
    def add_action(self, request, pk=None):
        lead = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = record_lead_action(
            lead=lead,
            action_type=LeadAction.Type.NOTE,
            actor=request.user,
            description=serializer.validated_data["description"],
            result=serializer.validated_data.get("result", ""),
            next_action=serializer.validated_data.get("next_action", ""),
        )
        next_action = serializer.validated_data.get("next_action")
        if next_action is not None:
            lead.next_action = next_action
            lead.save(update_fields=["next_action", "updated_at"])
        return Response(
            LeadActionSerializer(item, context=self.get_serializer_context()).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="convert-to-registration")
    @transaction.atomic
    def convert_to_registration(self, request, pk=None):
        lead = self.get_object()
        serializer = self.get_serializer(
            data=request.data,
            context={**self.get_serializer_context(), "lead": lead},
        )
        serializer.is_valid(raise_exception=True)
        try:
            registration, created = convert_lead_to_registration(
                lead_id=lead.id,
                actor=request.user,
                data=serializer.validated_data,
            )
        except DjangoValidationError as exc:
            raise ValidationError(exc.message_dict) from exc

        record_lead_action(
            lead=lead,
            action_type=LeadAction.Type.CONVERSION,
            actor=request.user,
            description=f"ثبت‌نام {registration.code} از این لید ساخته یا بازیابی شد.",
            result="ثبت‌نام ایجاد شد" if created else "ثبت‌نام از قبل وجود داشت",
        )
        return Response(
            {
                "created": created,
                "registration": RegistrationSerializer(
                    registration,
                    context=self.get_serializer_context(),
                ).data,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
