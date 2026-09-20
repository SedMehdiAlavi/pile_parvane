from reports.services import (
    build_bale_report,
)

from messaging.models import (
    ReportDelivery,)

from messaging.services import (
    send_bale_text,
)
from django.utils import timezone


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
            ReportDelivery.Status.FAILED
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
        delivery.status = (
            ReportDelivery.Status.SUCCESS
        )


        delivery.parts = (
            len(parts)
        )


        delivery.error = ""



        delivery.save(
            update_fields=[
                "status",
                "parts",
                "error",
                "updated_at",
            ]
        )


    except Exception as exc:

        delivery.status = (
            ReportDelivery.Status.FAILED
        )


        delivery.error = (
            str(exc)
        )


        delivery.save(
            update_fields=[
                "status",
                "error",
                "updated_at",
            ]
        )


    return delivery