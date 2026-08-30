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

    full_name = models.CharField(
        max_length=200,
        verbose_name="نام و نام خانوادگی",
    )

    mobile = models.CharField(
        max_length=11,
        unique=True,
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

    def __str__(self) -> str:
        return self.full_name