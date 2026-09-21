from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q

from core.models import BaseModel


def validate_service_weekdays(value):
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

    program_type = models.ForeignKey(
        "operations.ProgramType",
        related_name="services",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        verbose_name="نوع برنامه پیش‌فرض",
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
            self.program_type_id
            and self.organization_id
            and self.program_type.organization_id
            != self.organization_id
        ):
            errors["program_type"] = (
                "نوع برنامه باید متعلق به همین مجموعه باشد."
            )

        if (
            self.age_max_months is not None
            and self.age_max_months < self.age_min_months
        ):
            errors["age_max_months"] = (
                "حداکثر سن نمی‌تواند کمتر از حداقل سن باشد."
            )

        if errors:
            raise ValidationError(errors)

    @property
    def shift_count(self):
        prefetched = getattr(self, "_prefetched_objects_cache", {})
        if "schedules" in prefetched:
            return len(prefetched["schedules"])
        return self.schedules.count()

    def __str__(self) -> str:
        return self.title


class ServiceSchedule(BaseModel):
    service = models.ForeignKey(
        Service,
        related_name="schedules",
        on_delete=models.CASCADE,
        verbose_name="خدمت",
    )

    title = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="نام سانس",
    )

    weekdays = models.JSONField(
        default=list,
        validators=[validate_service_weekdays],
        verbose_name="روزهای هفته",
    )

    start_time = models.TimeField(
        verbose_name="ساعت شروع",
    )

    duration_minutes = models.PositiveIntegerField(
        default=60,
        validators=[MinValueValidator(1)],
        verbose_name="مدت به دقیقه",
    )

    position = models.PositiveIntegerField(
        default=0,
        verbose_name="ترتیب",
    )

    class Meta:
        verbose_name = "سانس خدمت"
        verbose_name_plural = "سانس‌های خدمت"
        ordering = ("position", "id")
        constraints = [
            models.CheckConstraint(
                condition=Q(duration_minutes__gte=1),
                name="service_schedule_duration_gte_1",
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.service_id
            and not self.service.organization_id
        ):
            raise ValidationError({
                "service": "خدمت باید متعلق به یک مجموعه باشد."
            })

    def __str__(self):
        return self.title or f"سانس {self.position + 1}"
