from django import template
from django.utils import timezone

from core.jalali import format_jalali_date

register = template.Library()


@register.filter
def jalali_date(value):
    if not value:
        return ""
    return format_jalali_date(value)


@register.filter
def jalali_datetime(value):
    if not value:
        return ""

    if timezone.is_aware(value):
        value = timezone.localtime(value)

    return f"{format_jalali_date(value)} - {value:%H:%M}"