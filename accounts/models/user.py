from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models


mobile_validator = RegexValidator(
    regex=r"^\+?[0-9]{11}$",
    message="شماره موبایل باید 11 رقم باشد.",
)


class User(AbstractUser):
    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="users",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    email = models.EmailField(
        verbose_name="ایمیل",
        unique=True,
    )

    mobile = models.CharField(
        max_length=11,
        unique=True,
        validators=[mobile_validator],
        verbose_name="شماره موبایل",
    )

    REQUIRED_FIELDS = [
        "organization",
        "email",
        "mobile",
    ]

    class Meta:
        verbose_name = "کاربر"
        verbose_name_plural = "کاربران"

    def __str__(self) -> str:
        return self.username