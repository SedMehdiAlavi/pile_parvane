from datetime import (
    datetime,
    time,
)
from zoneinfo import ZoneInfo

from core.jalali import format_jalali_date

from django.db.models import Count

from crm.models import (
    FollowUp,
    Lead,
    Registration,
)
from operations.models import (
    Instructor,
    Room,
)
from scheduling.models import Session


class ReportType:
    DAILY = "daily"
    FOLLOWUPS = "followups"
    LEADS = "leads"
    REGISTRATIONS = "registrations"
    FREE_DAY = "free_day"
    FREE_PERSON = "free_person"


class ReportShift:
    ALL = "all"
    MORNING = "morning"
    EVENING = "evening"


def _date_bounds(
    organization,
    report_date,
):
    tz = ZoneInfo(
        organization.timezone
    )

    start = datetime.combine(
        report_date,
        time.min,
        tzinfo=tz,
    )

    end = datetime.combine(
        report_date,
        time.max,
        tzinfo=tz,
    )

    return start, end


def _session_queryset(
    *,
    organization,
    report_date,
):
    start, end = _date_bounds(
        organization,
        report_date,
    )

    return (
        Session.objects
        .filter(
            program__organization=(
                organization
            ),
            starts_at__gte=start,
            starts_at__lte=end,
        )
        .exclude(
            status=Session.Status.CANCELLED
        )
        .select_related(
            "program",
            "program__type",
            "room",
        )
        .prefetch_related(
            "instructors",
        )
        .order_by(
            "starts_at"
        )
    )


def _shift_filter(
    sessions,
    shift,
    organization,
):
    if shift == ReportShift.ALL:
        return list(sessions)


    tz = ZoneInfo(
        organization.timezone
    )


    result = []

    for session in sessions:
        hour = (
            session.starts_at
            .astimezone(tz)
            .hour
        )

        if (
            shift
            == ReportShift.MORNING
            and hour < 15
        ):
            result.append(session)

        elif (
            shift
            == ReportShift.EVENING
            and hour >= 15
        ):
            result.append(session)


    return result


def _format_time(
    value,
    organization,
):
    tz = ZoneInfo(
        organization.timezone
    )

    return (
        value
        .astimezone(tz)
        .strftime("%H:%M")
    )


def _free_ranges(
    *,
    organization,
    sessions,
):
    open_minutes = (
        organization.open_time.hour
        * 60
        + organization.open_time.minute
    )

    close_minutes = (
        organization.close_time.hour
        * 60
        + organization.close_time.minute
    )


    busy = []

    tz = ZoneInfo(
        organization.timezone
    )


    for session in sessions:
        start = (
            session.starts_at
            .astimezone(tz)
        )

        end = (
            session.ends_at
            .astimezone(tz)
        )

        busy.append((
            start.hour * 60
            + start.minute,

            end.hour * 60
            + end.minute,
        ))


    busy.sort()


    free = []

    cursor = open_minutes


    for start, end in busy:
        if start > cursor:
            free.append((
                cursor,
                start,
            ))

        cursor = max(
            cursor,
            end,
        )


    if cursor < close_minutes:
        free.append((
            cursor,
            close_minutes,
        ))


    def format_minutes(value):
        return (
            f"{value // 60:02d}:"
            f"{value % 60:02d}"
        )


    return [
        (
            format_minutes(start),
            format_minutes(end),
        )
        for start, end in free
        if end > start
    ]


def build_bale_report(
    *,
    organization,
    report_type,
    report_date,
    shift=ReportShift.ALL,
    instructor=None,
):
    lines = [
        f"🦋 گزارش {organization.name}",
        f"🗓 {format_jalali_date(report_date)}",
    ]


    if report_type == ReportType.DAILY:
        sessions = _shift_filter(
            _session_queryset(
                organization=organization,
                report_date=report_date,
            ),
            shift,
            organization,
        )


        if shift == ReportShift.MORNING:
            lines.append(
                "☀️ شیفت صبح"
            )

        elif shift == ReportShift.EVENING:
            lines.append(
                "🌙 شیفت عصر"
            )

        else:
            lines.append(
                "همه شیفت‌ها"
            )


        for session in sessions:
            title = (
                session.program.title
            )

            if session.program.session_name:
                title += (
                    f" — "
                    f"{session.program.session_name}"
                )

            lines.append(
                "• "
                f"{_format_time(session.starts_at, organization)}"
                " | "
                f"{title}"
                " | "
                f"{session.room.title}"
            )


        if not sessions:
            lines.append(
                "برنامه‌ای ثبت نشده است."
            )


    elif report_type == ReportType.FOLLOWUPS:
        start, end = _date_bounds(
            organization,
            report_date,
        )

        follow_ups = (
            FollowUp.objects
            .filter(
                organization=organization,
                status=FollowUp.Status.OPEN,
                due_at__gte=start,
                due_at__lte=end,
            )
            .select_related(
                "assigned_to",
                "lead",
                "registration",
                "parent",
                "child",
            )
            .order_by("due_at", "id")
        )

        for follow_up in follow_ups:
            owner = "بدون مسئول"
            if follow_up.assigned_to:
                owner = (
                    follow_up.assigned_to.get_full_name()
                    or follow_up.assigned_to.username
                )
            target = follow_up.entity_label

            lines.append(
                f"• {follow_up.title}"
                f" | {target}"
                f" | {owner}"
                f" | {_format_time(follow_up.due_at, organization)}"
            )

        if not follow_ups.exists():
            lines.append(
                "پیگیری‌ای برای این روز نیست."
            )


    elif report_type == ReportType.LEADS:
        counts = {
            row["status"]:
                row["count"]
            for row in (
                Lead.objects
                .filter(
                    organization=organization
                )
                .values("status")
                .annotate(
                    count=Count("id")
                )
            )
        }


        for value, label in (
            Lead.Status.choices
        ):
            count = counts.get(
                value,
                0,
            )

            if count:
                lines.append(
                    f"• {label}: {count}"
                )


    elif (
        report_type
        == ReportType.REGISTRATIONS
    ):
        registrations = (
            Registration.objects
            .filter(
                organization=organization
            )
        )


        pending = (
            registrations
            .filter(
                payment_status=(
                    Registration
                    .PaymentStatus
                    .PENDING
                )
            )
            .count()
        )

        receipt = (
            registrations
            .filter(
                payment_status=(
                    Registration
                    .PaymentStatus
                    .RECEIPT_RECEIVED
                )
            )
            .count()
        )

        confirmed = (
            registrations
            .filter(
                status=(
                    Registration
                    .Status
                    .CONFIRMED
                )
            )
            .count()
        )


        lines.extend([
            f"• در انتظار پرداخت: {pending}",
            f"• رسید دریافت شده: {receipt}",
            f"• ثبت‌نام قطعی: {confirmed}",
        ])


    elif (
        report_type
        == ReportType.FREE_PERSON
    ):
        if instructor is None:
            raise ValueError(
                "برای گزارش تایم خالی شخص، مربی الزامی است."
            )


        sessions = list(
            _session_queryset(
                organization=organization,
                report_date=report_date,
            )
            .filter(
                instructors=instructor
            )
            .distinct()
        )


        free = _free_ranges(
            organization=organization,
            sessions=sessions,
        )


        lines.append(
            f"👤 {instructor.full_name}"
        )


        if free:
            for start, end in free:
                lines.append(
                    f"• خالی: "
                    f"{start} تا {end}"
                )

        else:
            lines.append(
                "تایم خالی وجود ندارد."
            )


    elif (
        report_type
        == ReportType.FREE_DAY
    ):
        rooms = (
            Room.objects
            .filter(
                organization=organization,
                is_active=True,
            )
            .order_by("title")
        )


        all_sessions = (
            _session_queryset(
                organization=organization,
                report_date=report_date,
            )
        )


        found = False


        for room in rooms:
            room_sessions = [
                session
                for session
                in all_sessions
                if session.room_id
                == room.id
            ]


            free = _free_ranges(
                organization=organization,
                sessions=room_sessions,
            )


            if not free:
                continue


            found = True

            lines.append(
                f"• {room.title}: "
                + "، ".join(
                    f"{start}–{end}"
                    for start, end
                    in free
                )
            )


        if not found:
            lines.append(
                "تایم خالی وجود ندارد."
            )


    else:
        raise ValueError(
            "نوع گزارش معتبر نیست."
        )


    return {
        "report_type":
            report_type,

        "report_date":
            report_date,

        "shift":
            shift,

        "text":
            "\n".join(
                lines
            ),
    }