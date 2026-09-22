from django.db import transaction
from django.db.models import Min
from django.utils import timezone

from crm.models import FollowUp, Lead, LeadAction
from crm.services.lead_history import record_lead_action


def sync_lead_follow_up_summary(lead_id):
    if not lead_id:
        return None

    next_due = (
        FollowUp.objects
        .filter(
            lead_id=lead_id,
            status=FollowUp.Status.OPEN,
        )
        .aggregate(value=Min("due_at"))["value"]
    )

    Lead.objects.filter(pk=lead_id).update(
        next_follow_up_at=next_due,
        updated_at=timezone.now(),
    )
    return next_due


@transaction.atomic
def complete_open_lead_followups(*, lead, actor=None, reason=""):
    now = timezone.now()
    rows = list(
        FollowUp.objects.select_for_update().filter(
            lead=lead,
            status=FollowUp.Status.OPEN,
        )
    )
    for follow_up in rows:
        follow_up.status = FollowUp.Status.DONE
        follow_up.completed_at = now
        follow_up.completed_by = (
            actor if getattr(actor, "is_authenticated", False) else None
        )
        follow_up.full_clean()
        follow_up.save(
            update_fields=[
                "status",
                "completed_at",
                "completed_by",
                "updated_at",
            ]
        )
        record_lead_action(
            lead=lead,
            action_type=LeadAction.Type.FOLLOW_UP_DONE,
            actor=actor,
            description=reason or f"پیگیری «{follow_up.title}» انجام شد.",
            result="انجام‌شده",
            follow_up=follow_up,
        )

    sync_lead_follow_up_summary(lead.id)
    return len(rows)


@transaction.atomic
def schedule_primary_lead_follow_up(
    *,
    lead,
    due_at,
    actor=None,
    title="",
    note="",
    priority=FollowUp.Priority.NORMAL,
):
    # Lock the lead row so two concurrent schedule requests cannot both
    # create a primary open follow-up.
    lead = (
        Lead.objects
        .select_for_update()
        .select_related("organization", "assigned_to")
        .get(pk=lead.pk)
    )

    existing = (
        FollowUp.objects
        .select_for_update()
        .filter(
            lead=lead,
            is_primary_for_lead=True,
            status=FollowUp.Status.OPEN,
        )
        .first()
    )

    if due_at is None:
        if existing:
            existing.status = FollowUp.Status.CANCELLED
            existing.completed_at = None
            existing.completed_by = None
            existing.full_clean()
            existing.save(
                update_fields=[
                    "status",
                    "completed_at",
                    "completed_by",
                    "updated_at",
                ]
            )
            record_lead_action(
                lead=lead,
                action_type=LeadAction.Type.FOLLOW_UP_CANCELLED,
                actor=actor,
                description=f"پیگیری «{existing.title}» لغو شد.",
                result="لغوشده",
                follow_up=existing,
            )
        sync_lead_follow_up_summary(lead.id)
        return None

    assigned_to = lead.assigned_to
    title = title.strip() if title else ""
    if not title:
        title = lead.next_action.strip() or f"پیگیری {lead.full_name}"

    if existing:
        existing.title = title
        existing.due_at = due_at
        existing.assigned_to = assigned_to
        existing.priority = priority
        existing.note = note or existing.note
        existing.notify = True
        existing.full_clean()
        existing.save()
        action_type = LeadAction.Type.FOLLOW_UP_UPDATED
        description = f"زمان پیگیری «{existing.title}» به‌روزرسانی شد."
        follow_up = existing
    else:
        follow_up = FollowUp(
            organization=lead.organization,
            title=title,
            due_at=due_at,
            assigned_to=assigned_to,
            created_by=(
                actor if getattr(actor, "is_authenticated", False) else None
            ),
            priority=priority,
            note=note,
            notify=True,
            is_primary_for_lead=True,
            lead=lead,
        )
        follow_up.full_clean()
        follow_up.save()
        action_type = LeadAction.Type.FOLLOW_UP_CREATED
        description = f"پیگیری «{follow_up.title}» ایجاد شد."

    record_lead_action(
        lead=lead,
        action_type=action_type,
        actor=actor,
        description=description,
        result=follow_up.get_status_display(),
        next_action=lead.next_action,
        follow_up=follow_up,
    )
    sync_lead_follow_up_summary(lead.id)
    return follow_up
