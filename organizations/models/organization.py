from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.core.exceptions import ValidationError
from django.db import models


def validate_timezone(value: str) -> None:
    try:
        ZoneInfo(value)
    except ZoneInfoNotFoundError as exc:
        raise ValidationError("منطقه زمانی واردشده معتبر نیست.") from exc


class Organization(models.Model):
    name = models.CharField(
        max_length=200,
        verbose_name="نام مجموعه",
    )

    slug = models.SlugField(
        max_length=200,
        unique=True,
        verbose_name="شناسه",
        help_text="شناسه یکتای مجموعه برای استفاده در URL",
    )

    phone = models.CharField(
        max_length=11,
        unique=True,
        verbose_name="شماره تماس",
    )

    email = models.EmailField(
        unique=True,
        verbose_name="ایمیل",
    )

    timezone = models.CharField(
        max_length=64,
        default="Asia/Tehran",
        validators=[validate_timezone],
        verbose_name="منطقه زمانی",
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name="فعال",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="زمان ایجاد",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="آخرین ویرایش",
    )

    class Meta:
        verbose_name = "مجموعه"
        verbose_name_plural = "مجموعه‌ها"

    def __str__(self) -> str:
        return self.name