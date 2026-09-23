from django.db import models

from core.models import BaseModel


class ReportSchedule(BaseModel):

    class Frequency(models.TextChoices):

        DAILY = (
            "daily",
            "روزانه",
        )

        WEEKLY = (
            "weekly",
            "هفتگی",
        )


    class ReportType(models.TextChoices):

        DAILY = (
            "daily",
            "برنامه روز",
        )

        FOLLOWUPS = (
            "followups",
            "پیگیری‌ها",
        )

        LEADS = (
            "leads",
            "وضعیت لیدها",
        )

        REGISTRATIONS = (
            "registrations",
            "وضعیت ثبت‌نام‌ها",
        )

        FREE_DAY = (
            "free_day",
            "تایم خالی روز",
        )

        FREE_PERSON = (
            "free_person",
            "تایم خالی مربی",
        )


    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="report_schedules",
        on_delete=models.CASCADE,
        verbose_name="مجموعه",
    )


    title = models.CharField(
        max_length=150,
        verbose_name="عنوان زمان‌بندی",
    )


    report_type = models.CharField(
        max_length=50,
        choices=ReportType.choices,
        verbose_name="نوع گزارش",
    )


    target = models.ForeignKey(
        "messaging.BaleTarget",
        related_name="report_schedules",
        on_delete=models.CASCADE,
        verbose_name="مقصد",
    )


    instructor = models.ForeignKey(
        "operations.Instructor",
        related_name="report_schedules",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="مربی گزارش",
    )


    frequency = models.CharField(
        max_length=20,
        choices=Frequency.choices,
        default=Frequency.DAILY,
        verbose_name="تناوب",
    )


    send_time = models.TimeField(
        verbose_name="زمان ارسال",
    )


    weekday = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="روز هفته",
    )


    shift = models.CharField(
        max_length=20,
        default="all",
        verbose_name="شیفت",
    )


    is_active = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name="فعال",
    )


    next_run_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        verbose_name="اجرای بعدی",
    )

    last_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="آخرین ارسال",
    )


    created_by = models.ForeignKey(
        "accounts.User",
        related_name="created_report_schedules",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="ایجادکننده",
    )


    class Meta:
        verbose_name = (
            "زمان‌بندی گزارش"
        )

        verbose_name_plural = (
            "زمان‌بندی گزارش‌ها"
        )

        ordering = [
            "send_time",
        ]

        permissions = [
            (
                "manage_report_schedule",
                "Can manage report schedules",
            ),
        ]


    def __str__(self):
        return self.title