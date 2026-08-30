from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from core.models import BaseModel
from django.db.models import F, Q


def validate_weekdays(value):
    if not isinstance(value, list):
        raise ValidationError("روزهای هفته باید به‌صورت لیست باشند.")

    if len(value) != len(set(value)):
        raise ValidationError("روزهای هفته نباید تکراری باشند.")

    if any(type(day) is not int or day not in range(7) for day in value):
        raise ValidationError("روزهای هفته باید عددی بین ۰ تا ۶ باشند.")


class Program(BaseModel):
    class ProgramType(models.TextChoices):
        RECURRING = "recurring", "تکرارشونده"
        ONE_TIME = "one_time", "تک‌جلسه‌ای"

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        ACTIVE = "active", "فعال"
        PAUSED = "paused", "متوقف‌شده"
        COMPLETED = "completed", "تکمیل‌شده"
        CANCELLED = "cancelled", "لغوشده"

    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="programs",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    service = models.ForeignKey(
        "operations.Service",
        related_name="programs",
        on_delete=models.PROTECT,
        verbose_name="خدمت",
    )

    room = models.ForeignKey(
        "operations.Room",
        related_name="programs",
        on_delete=models.PROTECT,
        verbose_name="اتاق پیش‌فرض",
    )

    created_by = models.ForeignKey(
        "accounts.User",
        related_name="created_programs",
        on_delete=models.PROTECT,
        verbose_name="ایجادکننده",
    )

    instructors = models.ManyToManyField(
        "operations.Instructor",
        through="ProgramInstructor",
        related_name="programs",
    )

    title = models.CharField(
        max_length=200,
        verbose_name="عنوان برنامه",
    )

    program_type = models.CharField(
        max_length=20,
        choices=ProgramType.choices,
        verbose_name="نوع برنامه",
    )

    start_date = models.DateField(
        verbose_name="تاریخ شروع",
    )

    end_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="تاریخ پایان",
    )

    weekdays = models.JSONField(
        default=list,
        validators=[validate_weekdays],
        verbose_name="روزهای هفته",
    )

    start_time = models.TimeField(
        verbose_name="ساعت شروع",
    )

    duration_minutes = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="مدت به دقیقه",
    )

    capacity = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name="ظرفیت",
        help_text="اگر خالی باشد، ظرفیت پیش‌فرض خدمت استفاده می‌شود.",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
        verbose_name="وضعیت",
    )

    class Meta:
        verbose_name = "برنامه"
        verbose_name_plural = "برنامه‌ها"
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(end_date__isnull=True)
                    | Q(end_date__gte=F("start_date"))
                ),
                name="program_end_date_gte_start_date",
            ),
            models.CheckConstraint(
                condition=Q(duration_minutes__gte=1),
                name="program_duration_gte_1",
            ),
            models.CheckConstraint(
                condition=(
                    Q(capacity__isnull=True)
                    | Q(capacity__gte=1)
                ),
                name="program_capacity_gte_1",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        errors = {}

        if self.end_date and self.end_date < self.start_date:
            errors["end_date"] = (
                "تاریخ پایان نمی‌تواند قبل از تاریخ شروع باشد."
            )

        if (
            self.program_type == self.ProgramType.RECURRING
            and not self.weekdays
        ):
            errors["weekdays"] = (
                "برای برنامه تکرارشونده حداقل یک روز انتخاب کنید."
            )

        if (
            self.service_id
            and self.organization_id
            and self.service.organization_id != self.organization_id
        ):
            errors["service"] = "خدمت باید متعلق به همین مجموعه باشد."

        if (
            self.room_id
            and self.organization_id
            and self.room.organization_id != self.organization_id
        ):
            errors["room"] = "اتاق باید متعلق به همین مجموعه باشد."

        if (
            self.created_by_id
            and self.organization_id
            and not self.created_by.is_superuser
            and self.created_by.organization_id != self.organization_id
        ):
            errors["created_by"] = (
                "ایجادکننده باید متعلق به همین مجموعه باشد."
            )

        if errors:
            raise ValidationError(errors)

    @property
    def effective_capacity(self) -> int:
        return self.capacity or self.service.capacity

    def __str__(self) -> str:
        return self.title