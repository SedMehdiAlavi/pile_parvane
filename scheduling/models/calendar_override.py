from django.core.exceptions import ValidationError
from django.db import models

from core.models import BaseModel


class CalendarOverride(BaseModel):
    class Status(models.TextChoices):
        HOLIDAY = (
            "holiday",
            "تعطیل",
        )

        OPEN = (
            "open",
            "باز استثنایی",
        )

    class Source(models.TextChoices):
        MANUAL = (
            "manual",
            "دستی",
        )

        OFFICIAL = (
            "official",
            "تعطیل رسمی",
        )

    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="calendar_overrides",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    date = models.DateField(
        db_index=True,
        verbose_name="تاریخ",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        db_index=True,
        verbose_name="وضعیت",
    )

    source = models.CharField(
        max_length=20,
        choices=Source.choices,
        default=Source.MANUAL,
        verbose_name="منبع",
    )

    note = models.CharField(
        max_length=500,
        blank=True,
        verbose_name="توضیحات",
    )

    created_by = models.ForeignKey(
        "accounts.User",
        related_name="created_calendar_overrides",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="ثبت‌کننده",
    )

    class Meta:
        verbose_name = "وضعیت استثنایی روز"
        verbose_name_plural = "وضعیت‌های استثنایی روز"

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "organization",
                    "date",
                ],
                name="unique_calendar_override_per_org_date",
            ),
        ]

        indexes = [
            models.Index(
                fields=[
                    "organization",
                    "date",
                ],
                name="calendar_override_org_date_idx",
            ),
        ]

        ordering = [
            "-date",
        ]

    def clean(self):
        super().clean()

        if (
            self.created_by_id
            and self.organization_id
            and not self.created_by.is_superuser
            and self.created_by.organization_id
            != self.organization_id
        ):
            raise ValidationError({
                "created_by":
                    "ثبت‌کننده باید متعلق به همین مجموعه باشد."
            })

    def __str__(self):
        return (
            f"{self.organization} - "
            f"{self.date} - "
            f"{self.get_status_display()}"
        )