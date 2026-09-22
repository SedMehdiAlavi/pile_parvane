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
from crm.permissions import FollowUpPermission
from crm.serializers import (
    FollowUpCompleteSerializer,
    FollowUpReopenSerializer,
    FollowUpSerializer,
)
from crm.services import record_lead_action, sync_lead_follow_up_summary


class FollowUpViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = (
        FollowUp.objects
        .select_related(
            "organization",
            "assigned_to",
            "created_by",
            "completed_by",
            "lead",
            "registration",
            "parent",
            "child",
        )
        .order_by("due_at", "id")
    )
    serializer_class = FollowUpSerializer
    permission_classes = [IsAuthenticated, FollowUpPermission]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = [
        "title",
        "note",
        "lead__full_name",
        "lead__mobile",
        "registration__code",
        "parent__name",
        "parent__phone",
        "child__name",
    ]
    ordering_fields = ["due_at", "priority", "status", "created_at"]
    ordering = ["due_at", "id"]

    def get_serializer_class(self):
        if self.action == "complete":
            return FollowUpCompleteSerializer
        if self.action == "reopen":
            return FollowUpReopenSerializer
        return FollowUpSerializer

    def _positive_int(self, name):
        value = self.request.query_params.get(name)
        if not value:
            return None
        try:
            value = int(value)
        except (TypeError, ValueError) as exc:
            raise ValidationError({name: "شناسه باید عدد صحیح باشد."}) from exc
        if value < 1:
            raise ValidationError({name: "شناسه نامعتبر است."})
        return value

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params

        status_value = params.get("status")
        if status_value:
            valid = {value for value, _ in FollowUp.Status.choices}
            if status_value not in valid:
                raise ValidationError({"status": "وضعیت پیگیری معتبر نیست."})
            queryset = queryset.filter(status=status_value)

        priority = params.get("priority")
        if priority:
            valid = {value for value, _ in FollowUp.Priority.choices}
            if priority not in valid:
                raise ValidationError({"priority": "اولویت معتبر نیست."})
            queryset = queryset.filter(priority=priority)

        assigned_to = self._positive_int("assigned_to")
        if assigned_to:
            queryset = queryset.filter(assigned_to_id=assigned_to)

        for field in ("lead", "registration", "parent", "child"):
            value = self._positive_int(field)
            if value:
                queryset = queryset.filter(**{f"{field}_id": value})

        due = params.get("due")
        now = timezone.now()
        if due == "overdue":
            queryset = queryset.filter(
                status=FollowUp.Status.OPEN,
                due_at__lt=now,
            )
        elif due == "today":
            queryset = queryset.filter(
                status=FollowUp.Status.OPEN,
                due_at__date=timezone.localdate(),
            )
        elif due == "upcoming":
            queryset = queryset.filter(
                status=FollowUp.Status.OPEN,
                due_at__gte=now,
            )
        elif due == "open":
            queryset = queryset.filter(status=FollowUp.Status.OPEN)
        elif due == "done":
            queryset = queryset.filter(status=FollowUp.Status.DONE)
        elif due and due != "all":
            raise ValidationError({
                "due": "مقدار باید open، overdue، today، upcoming یا done باشد."
            })

        return queryset

    @transaction.atomic
    def perform_create(self, serializer):
        follow_up = serializer.save()
        if follow_up.lead_id:
            list(
                Lead.objects
                .select_for_update()
                .filter(pk=follow_up.lead_id)
            )
            record_lead_action(
                lead=follow_up.lead,
                action_type=LeadAction.Type.FOLLOW_UP_CREATED,
                actor=self.request.user,
                description=f"پیگیری «{follow_up.title}» ایجاد شد.",
                result=follow_up.get_status_display(),
                follow_up=follow_up,
            )
            sync_lead_follow_up_summary(follow_up.lead_id)

    @transaction.atomic
    def perform_update(self, serializer):
        old_lead = serializer.instance.lead
        old_lead_id = serializer.instance.lead_id
        old_title = serializer.instance.title
        follow_up = serializer.save()
        new_lead_id = follow_up.lead_id
        lead_ids = sorted({old_lead_id, new_lead_id} - {None})
        if lead_ids:
            list(
                Lead.objects
                .select_for_update()
                .filter(pk__in=lead_ids)
                .order_by("pk")
            )

        if old_lead_id == new_lead_id and new_lead_id:
            record_lead_action(
                lead=follow_up.lead,
                action_type=LeadAction.Type.FOLLOW_UP_UPDATED,
                actor=self.request.user,
                description=f"پیگیری «{old_title}» ویرایش شد.",
                result=follow_up.get_status_display(),
                follow_up=follow_up,
            )
        else:
            if old_lead_id:
                record_lead_action(
                    lead=old_lead,
                    action_type=LeadAction.Type.FOLLOW_UP_DETACHED,
                    actor=self.request.user,
                    description=f"پیگیری «{old_title}» از این لید جدا شد.",
                    result=(
                        f"منتقل شد به {follow_up.lead.full_name}"
                        if new_lead_id
                        else "به پیگیری مستقل/پرونده دیگر تبدیل شد"
                    ),
                )
            if new_lead_id:
                record_lead_action(
                    lead=follow_up.lead,
                    action_type=LeadAction.Type.FOLLOW_UP_ATTACHED,
                    actor=self.request.user,
                    description=f"پیگیری «{follow_up.title}» به این لید متصل شد.",
                    result=follow_up.get_status_display(),
                    follow_up=follow_up,
                )

        for lead_id in lead_ids:
            sync_lead_follow_up_summary(lead_id)

    @transaction.atomic
    def perform_destroy(self, instance):
        lead = instance.lead
        title = instance.title
        lead_id = instance.lead_id
        if lead_id:
            list(
                Lead.objects
                .select_for_update()
                .filter(pk=lead_id)
            )
        super().perform_destroy(instance)
        if lead_id:
            record_lead_action(
                lead=lead,
                action_type=LeadAction.Type.FOLLOW_UP_CANCELLED,
                actor=self.request.user,
                description=f"پیگیری «{title}» حذف شد.",
                result="حذف‌شده",
            )
            sync_lead_follow_up_summary(lead_id)

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def complete(self, request, pk=None):
        permitted = self.get_object()
        follow_up = (
            FollowUp.objects
            .select_for_update()
            .select_related("lead")
            .get(pk=permitted.pk)
        )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if follow_up.lead_id:
            list(Lead.objects.select_for_update().filter(pk=follow_up.lead_id))

        if follow_up.status == FollowUp.Status.DONE:
            return Response(
                FollowUpSerializer(
                    follow_up,
                    context=self.get_serializer_context(),
                ).data
            )

        follow_up.status = FollowUp.Status.DONE
        follow_up.completed_at = timezone.now()
        follow_up.completed_by = request.user
        extra_note = serializer.validated_data.get("note", "").strip()
        if extra_note:
            follow_up.note = (
                f"{follow_up.note}\n{extra_note}".strip()
            )
        try:
            follow_up.full_clean()
        except DjangoValidationError as exc:
            raise ValidationError(exc.message_dict) from exc
        follow_up.save()

        if follow_up.lead_id:
            record_lead_action(
                lead=follow_up.lead,
                action_type=LeadAction.Type.FOLLOW_UP_DONE,
                actor=request.user,
                description=f"پیگیری «{follow_up.title}» انجام شد.",
                result="انجام‌شده",
                follow_up=follow_up,
            )
            sync_lead_follow_up_summary(follow_up.lead_id)

        return Response(
            FollowUpSerializer(
                follow_up,
                context=self.get_serializer_context(),
            ).data
        )

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def reopen(self, request, pk=None):
        permitted = self.get_object()
        follow_up = (
            FollowUp.objects
            .select_for_update()
            .select_related("lead")
            .get(pk=permitted.pk)
        )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if follow_up.lead_id:
            list(Lead.objects.select_for_update().filter(pk=follow_up.lead_id))

        due_at = serializer.validated_data.get("due_at")
        if due_at is not None:
            follow_up.due_at = due_at
        follow_up.status = FollowUp.Status.OPEN
        follow_up.completed_at = None
        follow_up.completed_by = None
        try:
            follow_up.full_clean()
        except DjangoValidationError as exc:
            raise ValidationError(exc.message_dict) from exc
        follow_up.save()

        if follow_up.lead_id:
            record_lead_action(
                lead=follow_up.lead,
                action_type=LeadAction.Type.FOLLOW_UP_REOPENED,
                actor=request.user,
                description=f"پیگیری «{follow_up.title}» بازگشایی شد.",
                result="باز",
                follow_up=follow_up,
            )
            sync_lead_follow_up_summary(follow_up.lead_id)

        return Response(
            FollowUpSerializer(
                follow_up,
                context=self.get_serializer_context(),
            ).data
        )
