from django.core.exceptions import ValidationError
from django.db import models

from core.models import BaseModel


class Attendance(BaseModel):
    class Status(models.TextChoices):
        UNMARKED = (
            "unmarked",
            "ثبت‌نشده",
        )
        PRESENT = (
            "present",
            "حاضر",
        )
        ABSENT = (
            "absent",
            "غایب",
        )
        MAKEUP = (
            "makeup",
            "جبرانی",
        )
        CANCELLED = (
            "cancelled",
            "جلسه لغوشده",
        )

    registration = models.ForeignKey(
        "crm.Registration",
        related_name="attendance_records",
        on_delete=models.PROTECT,
        verbose_name="ثبت‌نام",
    )

    child = models.ForeignKey(
        "crm.Child",
        related_name="attendance_records",
        on_delete=models.PROTECT,
        verbose_name="کودک",
    )

    program = models.ForeignKey(
        "scheduling.Program",
        related_name="attendance_records",
        on_delete=models.PROTECT,
        verbose_name="برنامه",
    )

    session = models.ForeignKey(
        "scheduling.Session",
        related_name="attendance_records",
        on_delete=models.PROTECT,
        verbose_name="جلسه",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UNMARKED,
        db_index=True,
        verbose_name="وضعیت",
    )

    note = models.TextField(
        blank=True,
        verbose_name="توضیحات",
    )

    recorded_by = models.ForeignKey(
        "accounts.User",
        related_name="recorded_attendance",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="ثبت‌کننده",
    )

    class Meta:
        verbose_name = "حضور و غیاب"
        verbose_name_plural = "حضور و غیاب"

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "registration",
                    "session",
                ],
                name="unique_registration_session_attendance",
            ),
        ]

        indexes = [
            models.Index(
                fields=[
                    "program",
                    "session",
                    "status",
                ],
                name="attendance_program_session_idx",
            ),
        ]

    def clean(self):
        super().clean()

        errors = {}

        if (
            self.registration_id
            and self.child_id
            and self.registration.child_id
            != self.child_id
        ):
            errors["child"] = (
                "کودک با ثبت‌نام مطابقت ندارد."
            )

        if (
            self.registration_id
            and self.program_id
            and self.registration.program_id
            != self.program_id
        ):
            errors["program"] = (
                "برنامه با ثبت‌نام مطابقت ندارد."
            )

        if (
            self.session_id
            and self.program_id
            and self.session.program_id
            != self.program_id
        ):
            errors["session"] = (
                "جلسه متعلق به این برنامه نیست."
            )

        if (
            self.recorded_by_id
            and not self.recorded_by.is_superuser
            and self.recorded_by.organization_id
            != self.registration.organization_id
        ):
            errors["recorded_by"] = (
                "ثبت‌کننده متعلق به این مجموعه نیست."
            )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return (
            f"{self.child} - "
            f"{self.session}"
        )