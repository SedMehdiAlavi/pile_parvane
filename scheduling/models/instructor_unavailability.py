from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

from core.models import BaseModel


class InstructorUnavailability(BaseModel):
    class RepeatMode(models.TextChoices):
        ONCE = "once", "فقط در یک روز / ساعت مشخص"
        WEEKLY = "weekly", "تا پایان ماه"
        WEEKLY_YEAR = "weekly_year", "تا پایان سال"

    class Weekday(models.IntegerChoices):
        SATURDAY = 5, "شنبه"
        SUNDAY = 6, "یکشنبه"
        MONDAY = 0, "دوشنبه"
        TUESDAY = 1, "سه‌شنبه"
        WEDNESDAY = 2, "چهارشنبه"
        THURSDAY = 3, "پنجشنبه"
        FRIDAY = 4, "جمعه"

    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="instructor_unavailability",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    instructor = models.ForeignKey(
        "operations.Instructor",
        related_name="unavailability_records",
        on_delete=models.PROTECT,
        verbose_name="مربی",
    )

    date = models.DateField(
        db_index=True,
        verbose_name="تاریخ شروع محدودیت",
    )

    start_time = models.TimeField(
        verbose_name="از ساعت",
    )

    end_time = models.TimeField(
        verbose_name="تا ساعت",
    )

    repeat_mode = models.CharField(
        max_length=20,
        choices=RepeatMode.choices,
        default=RepeatMode.ONCE,
        db_index=True,
        verbose_name="نوع محدودیت",
    )

    weekday = models.PositiveSmallIntegerField(
        choices=Weekday.choices,
        null=True,
        blank=True,
        verbose_name="روز هفته",
    )

    note = models.CharField(
        max_length=500,
        blank=True,
        verbose_name="توضیحات",
    )

    created_by = models.ForeignKey(
        "accounts.User",
        related_name="created_instructor_unavailability",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="ثبت‌کننده",
    )

    class Meta:
        verbose_name = "محدودیت زمانی مربی"
        verbose_name_plural = "محدودیت‌های زمانی مربیان"

        constraints = [
            models.CheckConstraint(
                condition=Q(
                    end_time__gt=F("start_time")
                ),
                name="unavailability_end_after_start",
            ),
        ]

        indexes = [
            models.Index(
                fields=[
                    "organization",
                    "instructor",
                    "date",
                ],
                name="instructor_unavail_idx",
            ),
        ]

    def clean(self):
        super().clean()

        errors = {}

        if (
            self.start_time
            and self.end_time
            and self.end_time <= self.start_time
        ):
            errors["end_time"] = (
                "زمان پایان باید بعد از زمان شروع باشد."
            )

        if self.repeat_mode == self.RepeatMode.ONCE:
            self.weekday = None
        elif self.weekday is None:
            errors["weekday"] = (
                "برای محدودیت تا پایان ماه یا سال، انتخاب روز هفته الزامی است."
            )

        if (
            self.organization_id
            and self.instructor_id
        ):
            from operations.models import (
                OrganizationInstructor,
            )

            membership_exists = (
                OrganizationInstructor.objects
                .filter(
                    organization_id=self.organization_id,
                    instructor_id=self.instructor_id,
                    is_active=True,
                )
                .exists()
            )

            if not membership_exists:
                errors["instructor"] = (
                    "این مربی همکاری فعالی با مجموعه ندارد."
                )

        if (
            self.created_by_id
            and self.organization_id
            and not self.created_by.is_superuser
            and self.created_by.organization_id
            != self.organization_id
        ):
            errors["created_by"] = (
                "ثبت‌کننده باید متعلق به همین مجموعه باشد."
            )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return (
            f"{self.instructor} - "
            f"{self.date} "
            f"{self.start_time}-{self.end_time}"
        )