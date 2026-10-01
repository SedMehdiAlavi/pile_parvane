from django.core.exceptions import ValidationError
from django.db import models

from core.models import BaseModel


def validate_service_weekdays(value):
    """Compatibility validator referenced by historical migrations only."""
    if not isinstance(value, list):
        raise ValidationError("روزهای هفته باید به‌صورت لیست باشند.")

    if not value:
        raise ValidationError("برای هر سانس حداقل یک روز هفته انتخاب کنید.")

    if len(value) != len(set(value)):
        raise ValidationError("روزهای هفته نباید تکراری باشند.")

    if any(type(day) is not int or day not in range(7) for day in value):
        raise ValidationError("روزهای هفته باید عددی بین ۰ تا ۶ باشند.")


class Service(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="services",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    title = models.CharField(
        max_length=200,
        verbose_name="عنوان خدمت",
    )

    rooms = models.ManyToManyField(
        "operations.Room",
        related_name="services",
        blank=True,
        verbose_name="اتاق‌های پیشنهادی",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="فعال",
    )

    registration_open = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name="ثبت‌نام باز است",
    )

    class Meta:
        verbose_name = "خدمت"
        verbose_name_plural = "خدمات"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "title"],
                name="unique_service_title_per_organization",
            ),
        ]

    def __str__(self) -> str:
        return self.title
