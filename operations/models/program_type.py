from django.core.exceptions import ValidationError
from django.db import models

from core.models import BaseModel


class ProgramType(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="program_types",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    name = models.CharField(
        max_length=150,
        verbose_name="نام نوع برنامه",
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name="فعال",
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        db_index=True,
        verbose_name="ترتیب",
    )

    archived_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان بایگانی",
    )

    created_by = models.ForeignKey(
        "accounts.User",
        related_name="created_program_types",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="ایجادکننده",
    )

    class Meta:
        verbose_name = "نوع برنامه"
        verbose_name_plural = "نوع‌های برنامه"

        ordering = [
            "sort_order",
            "id",
        ]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "organization",
                    "name",
                ],
                name="unique_program_type_per_org",
            ),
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
                    "ایجادکننده باید متعلق به همین مجموعه باشد."
            })

    def __str__(self):
        return self.name