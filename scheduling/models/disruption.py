from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from core.models import BaseModel


class Disruption(BaseModel):
    class Type(models.TextChoices):
        SPECIAL_EVENT = (
            "special_event",
            "فوق‌برنامه",
        )

        HOLIDAY = (
            "holiday",
            "تعطیلی",
        )

        INSTRUCTOR_UNAVAILABLE = (
            "instructor_unavailable",
            "عدم حضور مربی",
        )

        EMERGENCY = (
            "emergency",
            "اضطراری",
        )

    class Scope(models.TextChoices):
        SESSION = (
            "session",
            "یک جلسه",
        )

        TIME_RANGE = (
            "time_range",
            "بازه زمانی",
        )

    class Status(models.TextChoices):
        ACTIVE = (
            "active",
            "فعال",
        )

        RESOLVED = (
            "resolved",
            "بسته‌شده",
        )

    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="disruptions",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    disruption_type = models.CharField(
        max_length=40,
        choices=Type.choices,
        db_index=True,
        verbose_name="نوع اختلال",
    )

    scope = models.CharField(
        max_length=20,
        choices=Scope.choices,
        default=Scope.SESSION,
        db_index=True,
        verbose_name="دامنه",
    )

    starts_at = models.DateTimeField(
        verbose_name="شروع اختلال",
    )

    ends_at = models.DateTimeField(
        verbose_name="پایان اختلال",
    )

    affects_all = models.BooleanField(
        default=False,
        verbose_name="تمام جلسات بازه",
    )

    rooms = models.ManyToManyField(
        "operations.Room",
        related_name="disruptions",
        blank=True,
        verbose_name="اتاق‌های درگیر",
    )

    instructors = models.ManyToManyField(
        "operations.Instructor",
        related_name="disruptions",
        blank=True,
        verbose_name="مربیان درگیر",
    )

    reason = models.TextField(
        verbose_name="دلیل",
    )

    reported_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="زمان اعلام",
    )

    created_by = models.ForeignKey(
        "accounts.User",
        related_name="created_disruptions",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="ثبت‌کننده",
    )

    follow_up_by = models.ForeignKey(
        "accounts.User",
        related_name="follow_up_disruptions",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="مسئول پیگیری",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
        verbose_name="وضعیت",
    )

    resolved_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان بسته‌شدن",
    )

    resolved_by = models.ForeignKey(
        "accounts.User",
        related_name="resolved_disruptions",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="بسته‌شده توسط",
    )

    class Meta:
        verbose_name = "اختلال برنامه"
        verbose_name_plural = "اختلال‌های برنامه"

        constraints = [
            models.CheckConstraint(
                condition=Q(
                    ends_at__gt=F("starts_at")
                ),
                name="disruption_end_after_start",
            ),
        ]

        indexes = [
            models.Index(
                fields=[
                    "organization",
                    "starts_at",
                    "ends_at",
                ],
                name="disruption_org_time_idx",
            ),
        ]

        ordering = [
            "-starts_at",
        ]

    def clean(self):
        super().clean()

        errors = {}

        if (
            self.starts_at
            and self.ends_at
            and self.ends_at
            <= self.starts_at
        ):
            errors["ends_at"] = (
                "زمان پایان باید بعد از زمان شروع باشد."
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

        if (
            self.follow_up_by_id
            and self.organization_id
            and not self.follow_up_by.is_superuser
            and self.follow_up_by.organization_id
            != self.organization_id
        ):
            errors["follow_up_by"] = (
                "مسئول پیگیری باید متعلق به همین مجموعه باشد."
            )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return (
            f"{self.get_disruption_type_display()} - "
            f"{self.starts_at}"
        )