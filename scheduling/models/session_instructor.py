from django.core.exceptions import ValidationError
from django.db import models
from core.models import BaseModel
from django.db.models import Q


class SessionInstructor(BaseModel):
    class Role(models.TextChoices):
        PRIMARY = "primary", "مربی اصلی"
        ASSISTANT = "assistant", "دستیار"
        SUBSTITUTE = "substitute", "جایگزین"
        GUEST = "guest", "مهمان"

    session = models.ForeignKey(
        "scheduling.Session",
        related_name="instructor_assignments",
        on_delete=models.CASCADE,
        verbose_name="جلسه",
    )

    instructor = models.ForeignKey(
        "operations.Instructor",
        related_name="session_assignments",
        on_delete=models.PROTECT,
        verbose_name="مربی",
    )

    assigned_by = models.ForeignKey(
        "accounts.User",
        related_name="assigned_session_instructors",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="تخصیص‌دهنده",
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.ASSISTANT,
        verbose_name="نقش",
    )

    assigned_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="زمان تخصیص",
    )

    notes = models.TextField(
        blank=True,
        verbose_name="یادداشت",
    )

    class Meta:
        verbose_name = "مربی جلسه"
        verbose_name_plural = "مربیان جلسه"
        constraints = [
            models.UniqueConstraint(
                fields=["session", "instructor"],
                name="unique_instructor_per_session",
            ),
            models.UniqueConstraint(
                fields=["session"],
                condition=Q(role="primary"),
                name="one_primary_instructor_per_session",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        errors = {}

        if self.session_id and self.instructor_id:
            has_active_membership = (
                self.instructor.organization_memberships
                .filter(
                    organization_id=(
                        self.session.program.organization_id
                    ),
                    is_active=True,
                )
                .exists()
            )

            if not has_active_membership:
                errors["instructor"] = (
                    "این مربی همکاری فعالی با مجموعهٔ جلسه ندارد."
                )

        if (
            self.session_id
            and self.assigned_by_id
            and not self.assigned_by.is_superuser
            and self.assigned_by.organization_id
            != self.session.program.organization_id
        ):
            errors["assigned_by"] = (
                "تخصیص‌دهنده باید متعلق به مجموعهٔ جلسه باشد."
            )

        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return f"{self.session} - {self.instructor}"