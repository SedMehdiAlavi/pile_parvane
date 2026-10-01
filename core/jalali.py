from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from persiantools.jdatetime import JalaliDate


_PERSIAN_TO_ENGLISH = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)
_ENGLISH_TO_PERSIAN = str.maketrans(
    "0123456789",
    "۰۱۲۳۴۵۶۷۸۹",
)


def normalize_digits(value: str) -> str:
    return str(value).translate(_PERSIAN_TO_ENGLISH)


def persian_digits(value: str) -> str:
    return str(value).translate(_ENGLISH_TO_PERSIAN)


def parse_jalali_date(value: str) -> date:
    """Parse 1405/06/30 or 1405-06-30 (Persian/English digits) to Gregorian date."""
    raw = normalize_digits(value).strip().replace("-", "/")
    parts = raw.split("/")
    if len(parts) != 3:
        raise ValueError("فرمت تاریخ باید به شکل ۱۴۰۵/۰۶/۳۰ باشد.")

    year, month, day = (int(part) for part in parts)
    return JalaliDate(year, month, day).to_gregorian()


def to_jalali(value: date | datetime) -> JalaliDate:
    if isinstance(value, datetime):
        value = value.date()
    return JalaliDate(value)


def format_jalali_date(
    value: date | datetime | None,
    *,
    use_persian_digits: bool = True,
    separator: str = "/",
) -> str:
    if value is None:
        return ""

    jalali = to_jalali(value)
    text = (
        f"{jalali.year:04d}{separator}"
        f"{jalali.month:02d}{separator}"
        f"{jalali.day:02d}"
    )
    return persian_digits(text) if use_persian_digits else text


def jalali_month_start(value: date | datetime) -> date:
    jalali = to_jalali(value)
    return JalaliDate(jalali.year, jalali.month, 1).to_gregorian()


def jalali_month_end(value: date | datetime) -> date:
    jalali = to_jalali(value)
    if jalali.month == 12:
        next_year, next_month = jalali.year + 1, 1
    else:
        next_year, next_month = jalali.year, jalali.month + 1

    next_first = JalaliDate(next_year, next_month, 1).to_gregorian()
    return next_first - timedelta(days=1)


def jalali_month_length(year: int, month: int) -> int:
    if month == 12:
        next_year, next_month = year + 1, 1
    else:
        next_year, next_month = year, month + 1

    first = JalaliDate(year, month, 1).to_gregorian()
    next_first = JalaliDate(next_year, next_month, 1).to_gregorian()
    return (next_first - first).days


def same_jalali_month(left: date, right: date) -> bool:
    left_j = JalaliDate(left)
    right_j = JalaliDate(right)
    return (left_j.year, left_j.month) == (right_j.year, right_j.month)


def same_jalali_year(left: date, right: date) -> bool:
    return JalaliDate(left).year == JalaliDate(right).year


def add_one_jalali_month(
    value: date | datetime,
    *,
    timezone_name: str | None = None,
):
    """Add one Solar Hijri month while preserving day (clamped) and local clock time."""
    is_datetime = isinstance(value, datetime)
    original_tz = value.tzinfo if is_datetime else None

    if is_datetime and timezone_name:
        local_value = value.astimezone(ZoneInfo(timezone_name))
        source_date = local_value.date()
    else:
        local_value = value
        source_date = value.date() if is_datetime else value

    jalali = JalaliDate(source_date)
    if jalali.month == 12:
        target_year, target_month = jalali.year + 1, 1
    else:
        target_year, target_month = jalali.year, jalali.month + 1

    target_day = min(
        jalali.day,
        jalali_month_length(target_year, target_month),
    )
    target_date = JalaliDate(
        target_year,
        target_month,
        target_day,
    ).to_gregorian()

    if not is_datetime:
        return target_date

    result = local_value.replace(
        year=target_date.year,
        month=target_date.month,
        day=target_date.day,
    )

    if original_tz is not None and timezone_name:
        result = result.astimezone(original_tz)

    return result