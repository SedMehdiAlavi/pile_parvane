from django.db import models

from core.models import BaseModel


class ReportDelivery(BaseModel):

    class Status(models.TextChoices):

        PENDING = (
            "pending",
            "در حال ارسال",
        )

        SUCCESS = (
            "success",
            "موفق",
        )

        FAILED = (
            "failed",
            "ناموفق",
        )


    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="report_deliveries",
        on_delete=models.CASCADE,
        verbose_name="مجموعه",
    )


    schedule = models.ForeignKey(
        "messaging.ReportSchedule",
        related_name="deliveries",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="زمان‌بندی",
    )


    target = models.ForeignKey(
        "messaging.BaleTarget",
        related_name="report_deliveries",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="مقصد",
    )


    report_type = models.CharField(
        max_length=50,
        verbose_name="نوع گزارش",
    )


    report_date = models.DateField(
        verbose_name="تاریخ گزارش",
    )


    scheduled_for = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        verbose_name="نوبت زمان‌بندی‌شده",
    )


    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        db_index=True,
        verbose_name="وضعیت",
    )


    message = models.TextField(
        blank=True,
        default="",
        verbose_name="متن ارسال",
    )


    error = models.TextField(
        blank=True,
        default="",
        verbose_name="خطا",
    )


    parts = models.PositiveIntegerField(
        default=0,
        verbose_name="تعداد بخش‌ها",
    )


    class Meta:

        verbose_name = (
            "ارسال گزارش"
        )

        verbose_name_plural = (
            "تاریخچه ارسال گزارش‌ها"
        )

        ordering = [
            "-created_at",
        ]

        constraints = [
            models.UniqueConstraint(
                fields=["schedule", "scheduled_for"],
                condition=models.Q(
                    schedule__isnull=False,
                    scheduled_for__isnull=False,
                ),
                name="unique_scheduled_report_delivery",
            ),
        ]

        indexes = [
            models.Index(
                fields=[
                    "organization",
                    "created_at",
                ],
            ),

            models.Index(
                fields=[
                    "status",
                    "created_at",
                ],
            ),
        ]


    def __str__(self):

        return (
            f"{self.report_type}"
            f" - {self.status}"
        )