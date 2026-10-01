from __future__ import annotations

import json
import logging
import re
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.cache import cache
from django.db import transaction

from core.jalali import parse_jalali_date, to_jalali
from scheduling.models import OfficialHoliday

logger = logging.getLogger(__name__)

DEFAULT_REMOTE_TEMPLATE = (
    "https://raw.githubusercontent.com/iyazdanicharati/"
    "IranHollidaysJSON/main/{year}.json"
)
FAILED_SYNC_TTL = 6 * 60 * 60


def _remote_template() -> str:
    return getattr(
        settings,
        "OFFICIAL_HOLIDAY_SYNC_URL_TEMPLATE",
        DEFAULT_REMOTE_TEMPLATE,
    )


def _bundled_path(year: int) -> Path:
    return (
        Path(__file__).resolve().parents[1]
        / "data"
        / f"official_holidays_{year}.json"
    )


def _load_json_url(url: str):
    request = Request(
        url,
        headers={"User-Agent": "PileParvaneh/official-holiday-sync"},
    )
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def _text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        parts = [_text(item) for item in value]
        return " - ".join(part for part in parts if part)
    if isinstance(value, dict):
        for key in ("title", "description", "name", "event", "occasion"):
            text = _text(value.get(key))
            if text:
                return text
    return ""


def _boolish(value) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {
        "1", "true", "yes", "holiday", "تعطیل", "تعطیلات",
    }


def _date_from_candidate(value, year: int) -> date | None:
    if not value:
        return None
    if isinstance(value, dict):
        y = value.get("year") or value.get("y")
        m = value.get("month") or value.get("m")
        d = value.get("day") or value.get("d")
        if y and m and d:
            value = f"{y}/{m}/{d}"
        else:
            return None
    raw = str(value).strip()
    match = re.search(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", raw)
    if not match:
        return None
    y, m, d = (int(part) for part in match.groups())
    try:
        if 1300 <= y <= 1600:
            return parse_jalali_date(f"{y}/{m}/{d}")
        result = date(y, m, d)
        return result if to_jalali(result).year == year else None
    except (TypeError, ValueError):
        return None


def _item_date(item: dict, year: int) -> date | None:
    for key in (
        "date", "gregorian_date", "gregorianDate", "gregorian",
        "jalali_date", "jalaliDate", "jalali", "solar_date",
        "solarDate", "fullDate", "full_date",
    ):
        found = _date_from_candidate(item.get(key), year)
        if found:
            return found

    y = item.get("year")
    m = item.get("month")
    d = item.get("day")
    if y and m and d:
        return _date_from_candidate({"year": y, "month": m, "day": d}, year)
    return None


def _item_title(item: dict) -> str:
    for key in (
        "title", "description", "name", "occasion", "event",
        "holiday_title", "holidayTitle",
    ):
        result = _text(item.get(key))
        if result:
            return result

    events = item.get("events") or item.get("occasions")
    if isinstance(events, list):
        holiday_events = []
        for event in events:
            if isinstance(event, dict):
                marker = (
                    event.get("isHoliday")
                    if "isHoliday" in event
                    else event.get("is_holiday")
                )
                if marker is not None and not _boolish(marker):
                    continue
            text = _text(event)
            if text:
                holiday_events.append(text)
        return " - ".join(holiday_events)
    return _text(events)


def _looks_holiday(item: dict) -> bool:
    for key in (
        "isHoliday", "is_holiday", "holiday", "is_holiday_day",
        "officialHoliday", "official_holiday",
    ):
        if key in item:
            return _boolish(item.get(key))

    events = item.get("events") or item.get("occasions")
    if isinstance(events, list):
        for event in events:
            if isinstance(event, dict):
                for key in ("isHoliday", "is_holiday", "holiday"):
                    if key in event and _boolish(event.get(key)):
                        return True
    return False


def _walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def normalize_payload(payload, year: int) -> list[dict]:
    # Native PileParvaneh format.
    if isinstance(payload, dict) and isinstance(payload.get("holidays"), list):
        result = []
        for item in payload["holidays"]:
            if not isinstance(item, dict):
                continue
            day = _item_date(item, year)
            title = _item_title(item)
            if day and title and to_jalali(day).year == year:
                result.append({"date": day, "title": title})
        return result

    # Flexible adapter for public calendar feeds containing daily records.
    by_date: dict[date, list[str]] = {}
    for item in _walk(payload):
        if not _looks_holiday(item):
            continue
        day = _item_date(item, year)
        if not day or to_jalali(day).year != year:
            continue
        title = _item_title(item) or "تعطیل رسمی"
        by_date.setdefault(day, [])
        if title not in by_date[day]:
            by_date[day].append(title)

    return [
        {"date": day, "title": " - ".join(titles)}
        for day, titles in sorted(by_date.items())
    ]


@transaction.atomic
def save_holidays(year: int, holidays: list[dict], source_url: str = "") -> dict:
    if not holidays:
        raise ValueError("منبع آنلاین هیچ تعطیلی معتبری برای این سال برنگرداند.")

    seen_dates = set()
    created = updated = 0
    for item in holidays:
        obj, was_created = OfficialHoliday.objects.update_or_create(
            date=item["date"],
            defaults={
                "jalali_year": year,
                "title": item["title"],
                "source_url": source_url,
            },
        )
        seen_dates.add(obj.date)
        created += int(was_created)
        updated += int(not was_created)

    deleted, _ = OfficialHoliday.objects.filter(jalali_year=year).exclude(
        date__in=seen_dates
    ).delete()
    return {"created": created, "updated": updated, "deleted": deleted}


def sync_year(year: int, *, force: bool = False, payload=None, source_url: str = "") -> dict:
    if not force and OfficialHoliday.objects.filter(jalali_year=year).exists():
        return {"status": "cached", "year": year}

    if payload is None:
        bundled = _bundled_path(year)
        remote_url = _remote_template().format(year=year)

        if force:
            try:
                payload = _load_json_url(remote_url)
                source_url = source_url or remote_url
            except Exception:
                if not bundled.exists():
                    raise
                payload = json.loads(bundled.read_text(encoding="utf-8"))
                source_url = source_url or payload.get("source_url", "")
        elif bundled.exists():
            payload = json.loads(bundled.read_text(encoding="utf-8"))
            source_url = source_url or payload.get("source_url", "")
        else:
            source_url = source_url or remote_url
            payload = _load_json_url(source_url)

    holidays = normalize_payload(payload, year)
    stats = save_holidays(year, holidays, source_url)
    cache.delete(f"official-holidays-sync-failed:{year}")
    return {"status": "synced", "year": year, "count": len(holidays), **stats}


def ensure_year(year: int) -> dict:
    if OfficialHoliday.objects.filter(jalali_year=year).exists():
        return {"status": "cached", "year": year}

    fail_key = f"official-holidays-sync-failed:{year}"
    if cache.get(fail_key):
        return {"status": "deferred", "year": year}

    try:
        return sync_year(year)
    except Exception as exc:  # Calendar must stay usable if the remote feed is down.
        logger.warning("Automatic official holiday sync failed for %s: %s", year, exc)
        cache.set(fail_key, True, FAILED_SYNC_TTL)
        return {"status": "failed", "year": year, "detail": str(exc)}
