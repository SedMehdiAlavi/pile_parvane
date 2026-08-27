from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models


mobile_validator = RegexValidator(
    regex=r"^09[0-9]{9}$",
    message="شماره موبایل باید ۱۱ رقم و با 09 شروع شود.",
)


class Instructor(models.Model):
    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="instructors",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    user = models.OneToOneField(
        "accounts.User",
        related_name="instructor_profile",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="حساب کاربری",
    )

    full_name = models.CharField(
        max_length=200,
        verbose_name="نام و نام خانوادگی",
    )

    mobile = models.CharField(
        max_length=11,
        validators=[mobile_validator],
        verbose_name="شماره موبایل",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="فعال",
    )

    class Meta:
        verbose_name = "مربی"
        verbose_name_plural = "مربیان"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "mobile"],
                name="unique_instructor_mobile_per_organization",
            ),
        ]

    def clean(self) -> None:
        super().clean()

        if (
            self.user_id
            and self.user.organization_id != self.organization_id
        ):
            raise ValidationError({
                "user": "حساب کاربری و مربی باید متعلق به یک مجموعه باشند."
            })

    def __str__(self) -> str:
        return self.full_name