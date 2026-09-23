from datetime import datetime, timedelta, timezone as dt_timezone
from zoneinfo import ZoneInfo

from django.utils import timezone


def next_report_run(schedule, *, after=None):
    """Return the next UTC-aware run for a schedule in its organization TZ."""
    after = after or timezone.now()
    zone = ZoneInfo(schedule.organization.timezone)
    local_after = after.astimezone(zone)

    def at_local(day):
        return datetime.combine(day, schedule.send_time, tzinfo=zone)

    if schedule.frequency == schedule.Frequency.DAILY:
        candidate = at_local(local_after.date())
        if candidate <= local_after:
            candidate = at_local(local_after.date() + timedelta(days=1))
        return candidate.astimezone(dt_timezone.utc)

    if schedule.weekday is None:
        return None

    days_ahead = (int(schedule.weekday) - local_after.weekday()) % 7
    candidate = at_local(local_after.date() + timedelta(days=days_ahead))
    if candidate <= local_after:
        candidate = at_local(local_after.date() + timedelta(days=days_ahead + 7))
    return candidate.astimezone(dt_timezone.utc)
