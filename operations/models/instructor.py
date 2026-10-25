from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from core.models import BaseModel

mobile_validator = RegexValidator(
    regex=r"^09[0-9]{9}$",
    message="شماره موبایل باید ۱۱ رقم و با 09 شروع شود.",
)


class Instructor(BaseModel):
    organizations = models.ManyToManyField(
       "organizations.Organization",
       through="OrganizationInstructor",
       related_name="instructors",
    )

    # A registered instructor can be linked to an existing site account.
    # External instructors belong to a center for scheduling purposes only;
    # they have neither a site account nor formal membership.
    user = models.OneToOneField(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="instructor_profile",
        verbose_name="کاربر سایت",
    )

    external_organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="external_instructors",
        verbose_name="مجموعه استفاده‌کننده از مربی خارجی",
    )

    full_name = models.CharField(
        max_length=200,
        verbose_name="نام و نام خانوادگی",
    )

    mobile = models.CharField(
        max_length=11,
        unique=True,
        null=True,
        blank=True,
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

    def clean(self):
        super().clean()
        if self.user_id is not None and self.external_organization_id is not None:
            raise ValidationError({
                "user": "مربی نمی‌تواند هم‌زمان کاربر سایت و مربی خارجی باشد."
            })

    def is_available_for_organization(self, organization_id):
        if not self.is_active:
            return False
        if self.external_organization_id is not None:
            return self.external_organization_id == organization_id
        if self.user_id is not None and not self.user.is_active:
            return False
        return self.organization_memberships.filter(
            organization_id=organization_id,
            is_active=True,
        ).exists()

    def __str__(self) -> str:
        return self.full_name