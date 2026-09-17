from django.contrib.auth.models import (
    AbstractUser,
    Permission,
)
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from core.models import BaseModel
from django.db.models import Q


mobile_validator = RegexValidator(
    regex=r"^09[0-9]{9}$",
    message="شماره موبایل باید ۱۱ رقم و با 09 شروع شود.",
)


class User(AbstractUser, BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="users",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name="مجموعه",
    )

    email = models.EmailField(
        unique=True,
        verbose_name="ایمیل",
    )

    mobile = models.CharField(
        max_length=11,
        unique=True,
        validators=[mobile_validator],
        verbose_name="شماره موبایل",
    )
    
    bale_chat_id = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
        verbose_name="شناسه بله",
    )

    position = models.CharField(
        max_length=150,
        blank=True,
        default="",
        verbose_name="سمت",
    )

    email_verified_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان تأیید ایمیل",
    )
    
    denied_permissions = models.ManyToManyField(
        Permission,
        blank=True,
        related_name="denied_users",
        verbose_name="مجوزهای حذف‌شده",
    )

    REQUIRED_FIELDS = [
        "email",
        "mobile",
    ]

    class Meta:
        verbose_name = "کاربر"
        verbose_name_plural = "کاربران"

        permissions = [
            (
                "manage_user_access",
                "Can manage user roles and permission overrides",
            ),
        ]
        
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(is_superuser=True)
                    | Q(organization__isnull=False)
                ),
                name="user_requires_organization_unless_superuser",
            ),
        ]
        

    def clean(self) -> None:
        super().clean()

        if not self.is_superuser and self.organization_id is None:
            raise ValidationError({
                "organization": "انتخاب مجموعه برای کاربران عادی الزامی است."
            })

    def __str__(self) -> str:
        return self.username