from django.core.exceptions import ValidationError
from django.db import models
from core.models import BaseModel
from django.db.models import F, Q


class Session(BaseModel):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "زمان‌بندی‌شده"
        COMPLETED = "completed", "برگزارشده"
        CANCELLED = "cancelled", "لغوشده"

    program = models.ForeignKey(
        "scheduling.Program",
        related_name="sessions",
        on_delete=models.PROTECT,
        verbose_name="برنامه",
    )

    room = models.ForeignKey(
        "operations.Room",
        related_name="sessions",
        on_delete=models.PROTECT,
        verbose_name="اتاق",
    )

    instructors = models.ManyToManyField(
        "operations.Instructor",
        through="scheduling.SessionInstructor",
        related_name="sessions",
    )

    starts_at = models.DateTimeField(
        verbose_name="زمان شروع",
    )

    ends_at = models.DateTimeField(
        verbose_name="زمان پایان",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED,
        db_index=True,
        verbose_name="وضعیت",
    )

    is_conflict_overridden = models.BooleanField(
        default=False,
        verbose_name="تداخل تأیید شده",
    )

    override_by = models.ForeignKey(
        "accounts.User",
        related_name="overridden_sessions",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        verbose_name="تأییدکننده تداخل",
    )

    override_reason = models.TextField(
        blank=True,
        default="",
        verbose_name="دلیل تأیید تداخل",
    )

    overridden_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان تأیید تداخل",
    )

    class Meta:
        verbose_name = "جلسه"
        verbose_name_plural = "جلسه‌ها"
        indexes = [
            models.Index(
                fields=["room", "starts_at", "ends_at"],
                name="session_room_time_idx",
            ),
            models.Index(
                fields=["starts_at", "ends_at"],
                name="session_time_idx",
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(ends_at__gt=F("starts_at")),
                name="session_ends_after_starts",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        is_conflict_overridden=False,
                        override_by__isnull=True,
                        override_reason="",
                        overridden_at__isnull=True,
                    )
                    |
                    (
                        Q(
                            is_conflict_overridden=True,
                            override_by__isnull=False,
                            overridden_at__isnull=False,
                        )
                        & ~Q(override_reason="")
                    )
                ),
                name="session_override_fields_consistent",
            ),
        ]
        permissions = [
            (
                "override_session_conflict",
                "Can override session conflict",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        errors = {}

        if (
            self.starts_at
            and self.ends_at
            and self.ends_at <= self.starts_at
        ):
            errors["ends_at"] = (
                "زمان پایان باید بعد از زمان شروع باشد."
            )

        if (
            self.program_id
            and self.room_id
            and self.room.organization_id
            != self.program.organization_id
        ):
            errors["room"] = (
                "اتاق باید متعلق به مجموعهٔ برنامه باشد."
            )

        if self.is_conflict_overridden:
            if not self.override_by_id:
                errors["override_by"] = (
                    "تأییدکننده تداخل الزامی است."
                )

            if not self.override_reason.strip():
                errors["override_reason"] = (
                    "ثبت دلیل تأیید تداخل الزامی است."
                )

            if not self.overridden_at:
                errors["overridden_at"] = (
                    "زمان تأیید تداخل الزامی است."
                )

            if (
                self.override_by_id
                and self.program_id
                and not self.override_by.is_superuser
                and self.override_by.organization_id
                != self.program.organization_id
            ):
                errors["override_by"] = (
                    "تأییدکننده باید متعلق به مجموعهٔ برنامه باشد."
                )

        elif (
            self.override_by_id
            or self.override_reason
            or self.overridden_at
        ):
            errors["is_conflict_overridden"] = (
                "اطلاعات Override فقط برای جلسه متداخل مجاز است."
            )

        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return f"{self.program} - {self.starts_at}"