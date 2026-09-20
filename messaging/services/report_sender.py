from datetime import date

from django.utils import timezone

from messaging.models import (
    ReportDelivery,
)

from reports.services import (
    build_bale_report,
)

from messaging.services import (
    send_bale_text,
)


def send_scheduled_report(
    schedule,
):

    report_date = (
        timezone.localdate()
    )


    report = build_bale_report(
        organization=(
            schedule.organization
        ),

        report_type=(
            schedule.report_type
        ),

        report_date=(
            report_date
        ),

        shift=(
            schedule.shift
        ),
    )


    delivery = ReportDelivery.objects.create(
        organization=(
            schedule.organization
        ),

        schedule=schedule,

        target=(
            schedule.target
        ),

        report_type=(
            schedule.report_type
        ),

        report_date=(
            report_date
        ),

        message=(
            report["text"]
        ),

        status=(
            ReportDelivery.Status.SUCCESS
        ),
    )


    try:

        parts = send_bale_text(
            chat_id=(
                schedule
                .target
                .chat_id
            ),

            text=(
                report["text"]
            ),
        )


        delivery.parts = len(parts)

        delivery.save(
            update_fields=[
                "parts",
                "updated_at",
            ]
        )


    except Exception as exc:

        delivery.status = (
            ReportDelivery.Status.FAILED
        )

        delivery.error = str(exc)

        delivery.save(
            update_fields=[
                "status",
                "error",
                "updated_at",
            ]
        )


    return delivery
