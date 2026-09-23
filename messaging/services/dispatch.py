from datetime import timedelta

from core.jalali import add_one_jalali_month

from django.db import transaction
from django.utils import timezone

from accounts.models import User
from crm.models import Parent, Registration
from messaging.models import (
    Message,
    MessageDelivery,
)

from .bale import (
    BaleError,
    send_bale_text,
)


def _add_one_month(value, timezone_name):
    return add_one_jalali_month(
        value,
        timezone_name=timezone_name,
    )


def _next_run(message, current):
    if (
        message.schedule_type
        == Message.ScheduleType.DAILY
    ):
        return current + timedelta(
            days=1
        )

    if (
        message.schedule_type
        == Message.ScheduleType.WEEKLY
    ):
        return current + timedelta(
            days=7
        )

    if (
        message.schedule_type
        == Message.ScheduleType.MONTHLY
    ):
        return _add_one_month(
            current,
            message.organization.timezone,
        )

    return None


def _user_recipients(message):
    queryset = User.objects.filter(
        organization=message.organization,
        is_active=True,
    )

    if (
        message.recipient_mode
        == Message.RecipientMode.ALL
    ):
        return queryset

    if (
        message.recipient_mode
        == Message.RecipientMode.GROUP
    ):
        return queryset.filter(
            groups=message.group
        )

    return queryset.filter(
        pk__in=(
            message.recipient_users
            .values_list(
                "pk",
                flat=True,
            )
        )
    )


def _parent_recipients(message):
    queryset = Parent.objects.filter(
        organization=message.organization,
    )

    if (
        message.recipient_mode
        == Message.RecipientMode.ALL
    ):
        return queryset

    if (
        message.recipient_mode
        == Message.RecipientMode.PROGRAM
    ):
        parent_ids = (
            Registration.objects
            .filter(
                organization=(
                    message.organization
                ),
                program=message.program,
                status=(
                    Registration
                    .Status.CONFIRMED
                ),
            )
            .values_list(
                "parent_id",
                flat=True,
            )
            .distinct()
        )

        return queryset.filter(
            pk__in=parent_ids
        )

    return queryset.filter(
        pk__in=(
            message.recipient_parents
            .values_list(
                "pk",
                flat=True,
            )
        )
    )


def _message_text(message):
    return (
        f"🦋 {message.title}"
        f"\n\n{message.body}"
    )


def _deliver_bale(
    *,
    message,
    recipient,
    run_key,
):
    if isinstance(recipient, User):
        kwargs = {
            "user": recipient,
            "parent": None,
        }

        chat_id = (
            recipient.bale_chat_id
        )

    else:
        kwargs = {
            "user": None,
            "parent": recipient,
        }

        chat_id = (
            recipient.messenger_id
        )


    delivery, created = (
        MessageDelivery.objects
        .get_or_create(
            message=message,
            channel=(
                MessageDelivery
                .Channel.BALE
            ),
            run_key=run_key,
            defaults={
                **kwargs,
                "status": (
                    MessageDelivery
                    .Status.QUEUED
                ),
            },
            **kwargs,
        )
    )


    if (
        not created
        and delivery.status
        == MessageDelivery.Status.SENT
    ):
        return


    try:
        parts = send_bale_text(
            chat_id=chat_id,
            text=_message_text(
                message
            ),
        )

        delivery.status = (
            MessageDelivery.Status.SENT
        )

        delivery.parts = parts
        delivery.error = ""
        delivery.sent_at = timezone.now()

    except BaleError as exc:
        delivery.status = (
            MessageDelivery.Status.FAILED
        )

        delivery.error = str(exc)
        delivery.parts = 0

    delivery.save()


def _deliver_in_app(
    *,
    message,
    user,
    run_key,
):
    MessageDelivery.objects.get_or_create(
        message=message,
        user=user,
        parent=None,
        channel=(
            MessageDelivery
            .Channel.IN_APP
        ),
        run_key=run_key,
        defaults={
            "status": (
                MessageDelivery
                .Status.SENT
            ),
            "sent_at": timezone.now(),
        },
    )


@transaction.atomic
def dispatch_message(
    message_id,
):
    message = (
        Message.objects
        .select_for_update()
        .select_related(
            "organization",
            "group",
            "program",
        )
        .prefetch_related(
            "recipient_users",
            "recipient_parents",
        )
        .get(pk=message_id)
    )


    # Immediate/one-shot messages are idempotent: once sent, a repeated
    # dispatcher call must not produce a fresh run key and deliver again.
    if message.status == Message.Status.SENT:
        return message


    now = timezone.now()

    current_run = (
        message.next_run_at
        or message.scheduled_at
        or now
    )

    run_key = (
        current_run
        .isoformat()
    )


    if (
        message.audience
        == Message.Audience.USERS
    ):
        recipients = list(
            _user_recipients(
                message
            )
        )

    else:
        recipients = list(
            _parent_recipients(
                message
            )
        )


    if message.channel_in_app:
        for recipient in recipients:
            if isinstance(
                recipient,
                User,
            ):
                _deliver_in_app(
                    message=message,
                    user=recipient,
                    run_key=run_key,
                )


    if message.channel_bale:
        for recipient in recipients:
            _deliver_bale(
                message=message,
                recipient=recipient,
                run_key=run_key,
            )


    message.last_sent_at = now


    next_run = _next_run(
        message,
        current_run,
    )


    if next_run is not None:
        if (
            message.repeat_until
            and next_run
            > message.repeat_until
        ):
            next_run = None


    if next_run:
        message.status = (
            Message.Status.SCHEDULED
        )

        message.next_run_at = (
            next_run
        )

    else:
        message.status = (
            Message.Status.SENT
        )

        message.next_run_at = None


    message.save(
        update_fields=[
            "status",
            "next_run_at",
            "last_sent_at",
            "updated_at",
        ]
    )


    return message