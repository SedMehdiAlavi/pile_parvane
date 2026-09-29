import uuid
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone

from core.jalali import format_jalali_date
from crm.models import FollowUp
from messaging.models import Message
from scheduling.models import Session

from .dispatch import dispatch_message


_NAMESPACE = uuid.UUID("c8df74c1-c4b4-4b3b-b8c3-709d95cc5c7f")


def _operation_id(value):
    return uuid.uuid5(_NAMESPACE, str(value))


def _local_session_label(session):
    zone = ZoneInfo(session.program.organization.timezone)
    start = session.starts_at.astimezone(zone)
    return (
        f"{format_jalali_date(start.date())} ساعت {start.strftime('%H:%M')}"
    )


def _dispatch_after_commit(message_id):
    transaction.on_commit(lambda: dispatch_message(message_id), robust=True)


def _program_parent_message(*, program, event_key, title, body):
    operation_id = _operation_id(
        f"program-parent:{program.organization_id}:{event_key}"
    )
    message, created = Message.objects.get_or_create(
        operation_id=operation_id,
        defaults={
            "organization": program.organization,
            "sender": None,
            "title": title,
            "body": body,
            "priority": Message.Priority.IMPORTANT,
            "audience": Message.Audience.PARENTS,
            "recipient_mode": Message.RecipientMode.PROGRAM,
            "program": program,
            "channel_in_app": False,
            "channel_bale": True,
            "schedule_type": Message.ScheduleType.NOW,
            "status": Message.Status.PENDING,
            "related_type": "program",
            "related_id": str(program.id),
        },
    )
    if created:
        _dispatch_after_commit(message.id)
    return message


def notify_session_rescheduled(*, session, old_starts_at, old_room_title):
    program = session.program
    if not program.notify_schedule_changes:
        return None

    zone = ZoneInfo(program.organization.timezone)
    old_local = old_starts_at.astimezone(zone)
    event_key = (
        f"session:{session.id}:reschedule:{session.starts_at.isoformat()}:"
        f"{session.ends_at.isoformat()}:{session.room_id}"
    )
    body = (
        f"زمان جلسه «{program.title}» تغییر کرد.\n"
        f"زمان قبلی: {format_jalali_date(old_local.date())} "
        f"ساعت {old_local.strftime('%H:%M')}، {old_room_title}\n"
        f"زمان جدید: {_local_session_label(session)}، {session.room.title}"
    )
    return _program_parent_message(
        program=program,
        event_key=event_key,
        title="تغییر برنامه",
        body=body,
    )


def notify_session_cancelled(*, session):
    program = session.program
    if not program.notify_schedule_changes:
        return None
    return _program_parent_message(
        program=program,
        event_key=f"session:{session.id}:cancel",
        title="لغو جلسه",
        body=(
            f"جلسه «{program.title}» در {_local_session_label(session)} لغو شد."
        ),
    )


def notify_makeup_scheduled(*, session):
    program = session.program
    if not program.notify_schedule_changes:
        return None
    return _program_parent_message(
        program=program,
        event_key=(
            f"makeup:{session.original_session_id}:{session.starts_at.isoformat()}:"
            f"{session.room_id}"
        ),
        title="زمان جلسه جبرانی",
        body=(
            f"جلسه جبرانی «{program.title}» برای "
            f"{_local_session_label(session)} در {session.room.title} ثبت شد."
        ),
    )


def notify_program_cancelled(*, program, reason=""):
    if not program.notify_schedule_changes:
        return None
    body = f"برنامه «{program.title}» لغو شد."
    reason = (reason or "").strip()
    if reason:
        body += f"\nدلیل: {reason}"
    return _program_parent_message(
        program=program,
        event_key=f"program:{program.id}:cancelled:{program.updated_at.isoformat() if program.updated_at else 'now'}",
        title="لغو برنامه",
        body=body,
    )


def notify_program_schedule_updated(*, program, result):
    if not program.notify_schedule_changes:
        return None
    schedule_state = ";".join(
        f"{schedule.id}:{schedule.weekdays}:{schedule.start_time}:{schedule.duration_minutes}"
        for schedule in program.schedules.all().order_by("position", "id")
    )
    if not schedule_state:
        schedule_state = (
            f"legacy:{program.weekdays}:{program.start_time}:{program.duration_minutes}"
        )
    state_key = (
        f"program:{program.id}:schedule:{program.room_id}:{program.start_date}:"
        f"{schedule_state}:{program.session_count}"
    )
    return _program_parent_message(
        program=program,
        event_key=state_key,
        title="به‌روزرسانی برنامه",
        body=(
            f"برنامه «{program.title}» به‌روزرسانی شد. "
            f"جلسات تغییرکرده: {result['updated_session_count']}، "
            f"جلسات جدید: {result['created_session_count']}، "
            f"جلسات لغوشده: {result['cancelled_session_count']}."
        ),
    )


def process_followup_reminders(*, now=None):
    now = now or timezone.now()
    sent = 0
    followups = (
        FollowUp.objects
        .filter(
            notify=True,
            status=FollowUp.Status.OPEN,
            due_at__lte=now,
            due_at__gte=now - timedelta(days=1),
        )
        .select_related("organization", "assigned_to", "created_by")
        .order_by("due_at", "id")
    )

    for followup in followups:
        recipient = followup.assigned_to or followup.created_by
        if recipient is None:
            continue
        operation_id = _operation_id(
            f"followup-reminder:{followup.id}:{followup.due_at.isoformat()}:{recipient.id}"
        )
        message, created = Message.objects.get_or_create(
            operation_id=operation_id,
            defaults={
                "organization": followup.organization,
                "sender": None,
                "title": "یادآوری پیگیری",
                "body": f"پیگیری «{followup.title}» به زمان سررسید رسیده است.",
                "priority": Message.Priority.IMPORTANT,
                "audience": Message.Audience.USERS,
                "recipient_mode": Message.RecipientMode.SELECTED,
                "channel_in_app": True,
                "channel_bale": bool(recipient.bale_chat_id),
                "schedule_type": Message.ScheduleType.NOW,
                "status": Message.Status.PENDING,
                "related_type": "followup",
                "related_id": str(followup.id),
            },
        )
        if created:
            message.recipient_users.set([recipient])
        if created:
            dispatch_message(message.id)
            sent += 1
    return sent


def process_session_reminders(*, now=None):
    now = now or timezone.now()
    sent = 0
    sessions = (
        Session.objects
        .filter(
            status=Session.Status.SCHEDULED,
            starts_at__gt=now,
            starts_at__lte=now + timedelta(days=7),
            program__reminder_enabled=True,
            program__status="active",
        )
        .select_related("program", "program__organization", "room")
        .order_by("starts_at", "id")
    )

    for session in sessions:
        remind_at = session.starts_at - timedelta(
            minutes=session.program.reminder_minutes_before
        )
        if now < remind_at:
            continue
        program = session.program
        operation_id = _operation_id(
            f"session-reminder:{session.id}:{session.starts_at.isoformat()}"
        )
        note = (program.reminder_note or "").strip()
        body = f"یادآوری جلسه «{program.title}» در {_local_session_label(session)}."
        if note:
            body += f"\n{note}"
        message, created = Message.objects.get_or_create(
            operation_id=operation_id,
            defaults={
                "organization": program.organization,
                "sender": None,
                "title": "یادآوری جلسه",
                "body": body,
                "priority": Message.Priority.IMPORTANT,
                "audience": Message.Audience.PARENTS,
                "recipient_mode": Message.RecipientMode.PROGRAM,
                "program": program,
                "channel_in_app": False,
                "channel_bale": True,
                "schedule_type": Message.ScheduleType.NOW,
                "status": Message.Status.PENDING,
                "related_type": "session",
                "related_id": str(session.id),
            },
        )
        if created:
            dispatch_message(message.id)
            sent += 1
    return sent
