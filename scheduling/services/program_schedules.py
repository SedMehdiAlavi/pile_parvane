from django.core.exceptions import ValidationError

from scheduling.models import ProgramSchedule


SCHEDULE_FIELDS = (
    "title",
    "weekdays",
    "start_time",
    "duration_minutes",
)


def schedule_signature(data):
    weekdays = tuple(sorted(int(day) for day in (data.get("weekdays") or [])))
    start_time = data.get("start_time")
    if hasattr(start_time, "isoformat"):
        start_time = start_time.isoformat()
    return (
        weekdays,
        str(start_time or ""),
        int(data.get("duration_minutes") or 0),
    )


def _schedule_value(schedule, field, default=None):
    if isinstance(schedule, dict):
        return schedule.get(field, default)
    return getattr(schedule, field, default)


def _time_to_minutes(value):
    if value is None:
        return None
    if hasattr(value, "hour") and hasattr(value, "minute"):
        return value.hour * 60 + value.minute
    text = str(value)
    try:
        hour, minute = text[:5].split(":", 1)
        return int(hour) * 60 + int(minute)
    except (TypeError, ValueError):
        return None


def find_overlapping_schedule_pair(*, schedule_type, schedules_data):
    one_time = schedule_type == "one_time"

    for left_index, left in enumerate(schedules_data):
        left_start = _time_to_minutes(_schedule_value(left, "start_time"))
        left_duration = int(_schedule_value(left, "duration_minutes", 0) or 0)
        if left_start is None or left_duration < 1:
            continue
        left_end = left_start + left_duration
        left_days = set(_schedule_value(left, "weekdays", []) or [])

        for right_index in range(left_index + 1, len(schedules_data)):
            right = schedules_data[right_index]
            right_start = _time_to_minutes(_schedule_value(right, "start_time"))
            right_duration = int(_schedule_value(right, "duration_minutes", 0) or 0)
            if right_start is None or right_duration < 1:
                continue
            right_end = right_start + right_duration
            right_days = set(_schedule_value(right, "weekdays", []) or [])

            shares_day = one_time or bool(left_days & right_days)
            overlaps = left_start < right_end and right_start < left_end
            if shares_day and overlaps:
                return left_index + 1, right_index + 1

    return None


def _clear_schedule_prefetch(program):
    cache = getattr(program, "_prefetched_objects_cache", None)
    if cache is not None:
        cache.pop("schedules", None)


def _schedule_queryset(program):
    if not getattr(program, "pk", None):
        return ProgramSchedule.objects.none()
    return ProgramSchedule.objects.filter(program_id=program.pk).order_by("position", "id")


def current_schedule_data(program):
    return [
        {
            "id": schedule.id,
            "title": schedule.title,
            "weekdays": list(schedule.weekdays or []),
            "start_time": schedule.start_time,
            "duration_minutes": schedule.duration_minutes,
        }
        for schedule in _schedule_queryset(program)
    ]


def schedules_equal(program, schedules_data):
    current = current_schedule_data(program)
    if len(current) != len(schedules_data):
        return False

    for existing, incoming in zip(current, schedules_data, strict=True):
        incoming_id = incoming.get("id")
        if incoming_id is not None and int(incoming_id) != existing["id"]:
            return False
        if (incoming.get("title") or "").strip() != (existing["title"] or ""):
            return False
        if schedule_signature(incoming) != schedule_signature(existing):
            return False

    return True


def apply_primary_schedule_to_program(program, schedules_data):
    if not schedules_data:
        return

    primary = schedules_data[0]
    program.session_name = (primary.get("title") or "").strip()
    program.weekdays = list(primary.get("weekdays") or [])
    program.start_time = primary.get("start_time")
    program.duration_minutes = primary.get("duration_minutes")


def validate_schedule_collection(*, program, schedules_data):
    if not schedules_data:
        raise ValidationError({
            "schedules": "حداقل یک سانس برای برنامه تعریف کنید."
        })

    if len(schedules_data) > 30:
        raise ValidationError({
            "schedules": "حداکثر ۳۰ سانس برای هر برنامه قابل ثبت است."
        })

    seen = set()
    for index, raw_data in enumerate(schedules_data, start=1):
        weekdays = list(raw_data.get("weekdays") or [])
        if program.schedule_type == program.ScheduleType.RECURRING and not weekdays:
            raise ValidationError({
                "schedules": (
                    f"برای سانس {index} حداقل یک روز هفته انتخاب کنید."
                )
            })

        signature = schedule_signature(raw_data)
        if signature in seen:
            raise ValidationError({
                "schedules": (
                    f"سانس {index} با یک سانس دیگر زمان‌بندی یکسان دارد."
                )
            })
        seen.add(signature)

    overlap = find_overlapping_schedule_pair(
        schedule_type=program.schedule_type,
        schedules_data=schedules_data,
    )
    if overlap:
        left, right = overlap
        raise ValidationError({
            "schedules": (
                f"سانس‌های {left} و {right} در زمان برگزاری با هم تداخل دارند."
            )
        })


def sync_program_schedules(*, program, schedules_data):
    validate_schedule_collection(program=program, schedules_data=schedules_data)

    _clear_schedule_prefetch(program)
    existing = {
        schedule.id: schedule
        for schedule in _schedule_queryset(program)
    }
    kept_ids = set()

    for position, raw_data in enumerate(schedules_data):
        data = dict(raw_data)
        schedule_id = data.pop("id", None)

        if schedule_id is not None:
            schedule = existing.get(int(schedule_id))
            if schedule is None:
                raise ValidationError({
                    "schedules": (
                        f"سانس با شناسه {schedule_id} متعلق به این برنامه نیست."
                    )
                })
        else:
            schedule = ProgramSchedule(program=program)

        for field in SCHEDULE_FIELDS:
            if field in data:
                setattr(schedule, field, data[field])

        schedule.position = position
        schedule.full_clean()
        schedule.save()
        kept_ids.add(schedule.id)

    ProgramSchedule.objects.filter(program_id=program.pk).exclude(
        id__in=kept_ids
    ).delete()

    _clear_schedule_prefetch(program)
    ordered = list(_schedule_queryset(program))
    if ordered:
        primary = ordered[0]
        program.session_name = primary.title
        program.weekdays = list(primary.weekdays or [])
        program.start_time = primary.start_time
        program.duration_minutes = primary.duration_minutes

    _clear_schedule_prefetch(program)
    return ordered
