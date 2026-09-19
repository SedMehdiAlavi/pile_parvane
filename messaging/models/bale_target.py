from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q

from core.models import BaseModel


chat_id_validator = RegexValidator(
    regex=r"^-?\d+$",
    message="Chat ID بله معتبر نیست.",
)


class BaleTarget(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="bale_targets",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    title = models.CharField(
        max_length=150,
        verbose_name="عنوان مقصد",
    )

    chat_id = models.CharField(
        max_length=100,
        validators=[chat_id_validator],
        verbose_name="Chat ID",
    )

    is_default = models.BooleanField(
        default=False,
        db_index=True,
        verbose_name="مقصد پیش‌فرض",
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name="فعال",
    )

    created_by = models.ForeignKey(
        "accounts.User",
        related_name="created_bale_targets",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="ایجادکننده",
    )

    class Meta:
        verbose_name = "مقصد بله"
        verbose_name_plural = "مقصدهای بله"

        ordering = [
            "-is_default",
            "title",
        ]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "organization",
                    "chat_id",
                ],
                name="unique_bale_target_per_org",
            ),

            models.UniqueConstraint(
                fields=[
                    "organization",
                ],
                condition=Q(
                    is_default=True
                ),
                name="unique_default_bale_target_per_org",
            ),
        ]

        permissions = [
            (
                "view_reports",
                "Can view reports",
            ),
            (
                "send_reports",
                "Can send reports",
            ),
            (
                "manage_sending_center",
                "Can manage sending center",
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.created_by_id
            and not self.created_by.is_superuser
            and self.created_by.organization_id
            != self.organization_id
        ):
            raise ValidationError({
                "created_by":
                    "ایجادکننده باید متعلق به همین مجموعه باشد."
            })

    def __str__(self):
        return (
            f"{self.title} "
            f"({self.chat_id})"
        )