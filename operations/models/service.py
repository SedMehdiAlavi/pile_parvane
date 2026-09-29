from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q

from core.models import BaseModel


def validate_service_weekdays(value):
    """Compatibility validator referenced by historical migrations only."""
    if not isinstance(value, list):
        raise ValidationError("روزهای هفته باید به‌صورت لیست باشند.")

    if not value:
        raise ValidationError("برای هر سانس حداقل یک روز هفته انتخاب کنید.")

    if len(value) != len(set(value)):
        raise ValidationError("روزهای هفته نباید تکراری باشند.")

    if any(type(day) is not int or day not in range(7) for day in value):
        raise ValidationError("روزهای هفته باید عددی بین ۰ تا ۶ باشند.")


class Service(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="services",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    title = models.CharField(
        max_length=200,
        verbose_name="عنوان خدمت",
    )

    description = models.TextField(
        verbose_name="توضیحات",
    )

    capacity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="ظرفیت پیش‌فرض",
    )

    age_min_months = models.PositiveIntegerField(
        default=0,
        verbose_name="حداقل سن به ماه",
    )

    age_max_months = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="حداکثر سن به ماه",
    )

    tuition = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="شهریه",
    )

    rooms = models.ManyToManyField(
        "operations.Room",
        related_name="services",
        blank=True,
        verbose_name="اتاق‌های پیشنهادی",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="فعال",
    )

    registration_open = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name="ثبت‌نام باز است",
    )

    class Meta:
        verbose_name = "خدمت"
        verbose_name_plural = "خدمات"

        constraints = [
            models.UniqueConstraint(
                fields=["organization", "title"],
                name="unique_service_title_per_organization",
            ),
            models.CheckConstraint(
                condition=Q(capacity__gte=1),
                name="service_capacity_gte_1",
            ),
            models.CheckConstraint(
                condition=Q(age_min_months__gte=0),
                name="service_age_min_gte_0",
            ),
            models.CheckConstraint(
                condition=(
                    Q(age_max_months__isnull=True)
                    | Q(age_max_months__gte=F("age_min_months"))
                ),
                name="service_age_max_gte_min",
            ),
            models.CheckConstraint(
                condition=Q(tuition__gte=0),
                name="service_tuition_gte_0",
            ),
        ]

    def clean(self):
        super().clean()

        errors = {}

        if (
            self.age_max_months is not None
            and self.age_max_months < self.age_min_months
        ):
            errors["age_max_months"] = (
                "حداکثر سن نمی‌تواند کمتر از حداقل سن باشد."
            )

        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return self.title
