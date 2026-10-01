from django.db import models

from core.models import BaseModel


class OfficialHoliday(BaseModel):
    date = models.DateField(
        unique=True,
        db_index=True,
        verbose_name="تاریخ",
    )

    jalali_year = models.PositiveSmallIntegerField(
        db_index=True,
        verbose_name="سال شمسی",
    )

    title = models.CharField(
        max_length=500,
        verbose_name="عنوان تعطیلی رسمی",
    )

    source_url = models.URLField(
        max_length=500,
        blank=True,
        verbose_name="منبع رسمی",
    )

    class Meta:
        verbose_name = "تعطیلی رسمی کشور"
        verbose_name_plural = "تعطیلات رسمی کشور"
        ordering = ["date"]

    def __str__(self):
        return f"{self.date} - {self.title}"
