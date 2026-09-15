from datetime import time
from django.db.models import F, Q
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from django.core.exceptions import ValidationError
from django.db import models
from core.models import BaseModel


def validate_timezone(value: str) -> None:
    try:
        ZoneInfo(value)
    except ZoneInfoNotFoundError as exc:
        raise ValidationError("منطقه زمانی واردشده معتبر نیست.") from exc


def default_closed_weekdays():
    # Python weekday:
    # Monday=0 ... Thursday=3, Friday=4
    return [3, 4]


def validate_closed_weekdays(value):
    if not isinstance(value, list):
        raise ValidationError(
            "روزهای تعطیل باید به‌صورت لیست باشند."
        )

    if len(value) != len(set(value)):
        raise ValidationError(
            "روزهای تعطیل نباید تکراری باشند."
        )

    if any(
        type(day) is not int
        or day not in range(7)
        for day in value
    ):
        raise ValidationError(
            "روزهای هفته باید بین ۰ تا ۶ باشند."
        )

class Organization(BaseModel):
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
    
    open_time = models.TimeField(
        default=time(17, 0),
        verbose_name="ساعت شروع فعالیت",
    )

    close_time = models.TimeField(
        default=time(21, 0),
        verbose_name="ساعت پایان فعالیت",
    )

    closed_weekdays = models.JSONField(
        default=default_closed_weekdays,
        validators=[validate_closed_weekdays],
        verbose_name="روزهای تعطیل پیش‌فرض",
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name="فعال",
    )


    class Meta:
        verbose_name = "مجموعه"
        verbose_name_plural = "مجموعه‌ها"
        constraints = [
            models.CheckConstraint(
                condition=Q(
                    close_time__gt=F("open_time")
                ),
                name="organization_close_after_open",
            ),
        ]
        
    def clean(self):
        super().clean()

        if (
            self.open_time
            and self.close_time
            and self.close_time <= self.open_time
        ):
            raise ValidationError({
                "close_time":
                    "ساعت پایان باید بعد از ساعت شروع باشد."
            })

    def __str__(self) -> str:
        return self.name