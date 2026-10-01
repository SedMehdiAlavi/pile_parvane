from datetime import timedelta
from zoneinfo import ZoneInfo

from core.jalali import to_jalali
from scheduling.models import CalendarOverride, OfficialHoliday


def load_calendar_overrides(
    *,
    organization,
    starts_at,
    ends_at,
):
    zone = ZoneInfo(
        organization.timezone
    )

    local_start = starts_at.astimezone(
        zone
    )

    local_end_marker = (
        ends_at
        - timedelta(microseconds=1)
    ).astimezone(zone)

    rows = (
        CalendarOverride.objects
        .filter(
            organization=organization,
            date__gte=local_start.date(),
            date__lte=local_end_marker.date(),
        )
    )

    return {
        row.date: row
        for row in rows
    }



def load_official_holidays(
    *,
    starts_at,
    ends_at,
    timezone_name,
):
    zone = ZoneInfo(timezone_name)
    local_start = starts_at.astimezone(zone)
    local_end_marker = (
        ends_at - timedelta(microseconds=1)
    ).astimezone(zone)

    # Keep holiday data ready even when scheduling happens before anyone opens the calendar.
    from scheduling.services.official_holiday_sync import ensure_year

    start_year = to_jalali(local_start.date()).year
    end_year = to_jalali(local_end_marker.date()).year
    for jalali_year in range(start_year, end_year + 1):
        ensure_year(jalali_year)

    rows = OfficialHoliday.objects.filter(
        date__gte=local_start.date(),
        date__lte=local_end_marker.date(),
    )

    return {row.date: row for row in rows}

def calendar_day_status(
    *,
    organization,
    date,
    overrides=None,
):
    override = None

    if overrides is not None:
        override = overrides.get(date)

    else:
        override = (
            CalendarOverride.objects
            .filter(
                organization=organization,
                date=date,
            )
            .first()
        )

    if override:
        if (
            override.status
            == CalendarOverride.Status.HOLIDAY
        ):
            return "holiday", override

        if (
            override.status
            == CalendarOverride.Status.OPEN
        ):
            return "open", override

    if date.weekday() in (
        organization.closed_weekdays
        or []
    ):
        return "closed", None

    return "open", None


def find_calendar_conflicts(
    *,
    organization,
    starts_at,
    ends_at,
    overrides=None,
    official_holidays=None,
):
    zone = ZoneInfo(
        organization.timezone
    )

    local_start = starts_at.astimezone(
        zone
    )

    local_end = ends_at.astimezone(
        zone
    )

    local_end_marker = (
        ends_at
        - timedelta(microseconds=1)
    ).astimezone(zone)

    if overrides is None:
        overrides = load_calendar_overrides(
            organization=organization,
            starts_at=starts_at,
            ends_at=ends_at,
        )

    if official_holidays is None:
        official_holidays = load_official_holidays(
            starts_at=starts_at,
            ends_at=ends_at,
            timezone_name=organization.timezone,
        )

    conflicts = []

    current_date = local_start.date()
    last_date = local_end_marker.date()

    while current_date <= last_date:
        status, override = (
            calendar_day_status(
                organization=organization,
                date=current_date,
                overrides=overrides,
            )
        )

        if status == "holiday":
            conflicts.append({
                "type": "calendar",
                "source": "calendar_override",
                "resource_id": organization.id,
                "resource_name": organization.name,
                "conflicting_session_id": None,
                "calendar_override_id": override.id,
                "starts_at": starts_at,
                "ends_at": ends_at,
                "note": override.note or "این روز تعطیل ثبت شده است.",
            })

        elif override is None and current_date in official_holidays:
            official_holiday = official_holidays[current_date]
            conflicts.append({
                "type": "calendar",
                "source": "official_holiday",
                "resource_id": organization.id,
                "resource_name": organization.name,
                "conflicting_session_id": None,
                "calendar_override_id": None,
                "official_holiday_id": official_holiday.id,
                "starts_at": starts_at,
                "ends_at": ends_at,
                "note": f"تعطیل رسمی کشور: {official_holiday.title}",
            })

        elif status == "closed":
            conflicts.append({
                "type": "calendar",
                "source": "default_closed_day",
                "resource_id":
                    organization.id,
                "resource_name":
                    organization.name,
                "conflicting_session_id":
                    None,
                "calendar_override_id":
                    None,
                "starts_at":
                    starts_at,
                "ends_at":
                    ends_at,
                "note":
                    "این روز تعطیل پیش‌فرض مجموعه است.",
            })

        current_date += timedelta(
            days=1
        )

    outside_hours = (
        local_start.date()
        != local_end_marker.date()
        or local_start.time()
        < organization.open_time
        or local_end.time()
        > organization.close_time
    )

    if outside_hours:
        conflicts.append({
            "type": "calendar",
            "source": "business_hours",
            "resource_id":
                organization.id,
            "resource_name":
                organization.name,
            "conflicting_session_id":
                None,
            "calendar_override_id":
                None,
            "starts_at":
                starts_at,
            "ends_at":
                ends_at,
            "note": (
                "جلسه خارج از ساعت فعالیت مجموعه است: "
                f"{organization.open_time:%H:%M} تا "
                f"{organization.close_time:%H:%M}"
            ),
        })

    return conflicts