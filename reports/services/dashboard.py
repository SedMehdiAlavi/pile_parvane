from collections import Counter

from django.db.models import (
    Count,
    Sum,
)

from crm.models import (
    Child,
    Lead,
    Payment,
    Registration,
)
from operations.models import Service


def build_reports_dashboard(
    organization,
):
    revenue = (
        Payment.objects
        .filter(
            registration__organization=(
                organization
            ),
            status=Payment.Status.CONFIRMED,
        )
        .aggregate(
            total=Sum("amount")
        )["total"]
        or 0
    )


    lead_count = (
        Lead.objects
        .filter(
            organization=organization
        )
        .count()
    )


    confirmed_count = (
        Registration.objects
        .filter(
            organization=organization,
            status=(
                Registration
                .Status
                .CONFIRMED
            ),
        )
        .count()
    )


    conversion_rate = (
        round(
            confirmed_count
            / lead_count
            * 100
        )
        if lead_count
        else 0
    )


    children_count = (
        Child.objects
        .filter(
            organization=organization
        )
        .count()
    )


    active_services_count = (
        Service.objects
        .filter(
            organization=organization,
            is_active=True,
        )
        .count()
    )


    popular_services = list(
        Registration.objects
        .filter(
            organization=organization
        )
        .values(
            "service_id",
            "service__title",
        )
        .annotate(
            count=Count("id")
        )
        .order_by(
            "-count",
            "service__title",
        )[:8]
    )


    reasons = Counter()

    lost_leads = (
        Lead.objects
        .filter(
            organization=organization,
            status=Lead.Status.LOST,
        )
        .values_list(
            "notes",
            flat=True,
        )
    )


    for note in lost_leads:
        reason = (
            str(note or "").strip()
            or "ثبت نشده"
        )

        reasons[reason] += 1


    lost_reasons = [
        {
            "reason": reason,
            "count": count,
        }
        for reason, count
        in reasons.most_common()
    ]


    return {
        "metrics": {
            "revenue":
                int(revenue),

            "conversion_rate":
                conversion_rate,

            "children_count":
                children_count,

            "active_services_count":
                active_services_count,

            "lead_count":
                lead_count,

            "confirmed_registrations":
                confirmed_count,
        },

        "popular_services": [
            {
                "service_id":
                    row["service_id"],

                "title":
                    row[
                        "service__title"
                    ],

                "count":
                    row["count"],
            }
            for row in popular_services
        ],

        "lost_lead_reasons":
            lost_reasons,
    }