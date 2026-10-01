from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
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
    class ScheduleType(models.TextChoices):
        RECURRING = "recurring", "تکرارشونده"
        ONE_TIME = "one_time", "تک‌جلسه‌ای"

    class Status(models.TextChoices):
        DRAFT = "draft", "پیش‌نویس"
        ACTIVE = "active", "فعال"
        PAUSED = "paused", "متوقف‌شده"
        COMPLETED = "completed", "تکمیل‌شده"
        CANCELLED = "cancelled", "لغوشده"

    class RepeatMode(models.TextChoices):
        COUNT = (
            "count",
            "تعداد مشخص",
        )

        MONTH = (
            "month",
            "تا پایان ماه",
        )

        OPEN = (
            "open",
            "پرونده باز / قابل تمدید",
        )
        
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

    schedule_type = models.CharField(
        max_length=20,
        choices=ScheduleType.choices,
        verbose_name="نحوه برگزاری",
    )

    repeat_mode = models.CharField(
        max_length=20,
        choices=RepeatMode.choices,
        blank=True,
        default="",
        db_index=True,
        verbose_name="روش ساخت جلسات",
    )

    session_count = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(1),
        ],
        verbose_name="تعداد جلسات",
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
        blank=True,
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
        validators=[MinValueValidator(1)],
        verbose_name="ظرفیت",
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

    notify_schedule_changes = models.BooleanField(
        default=False,
        verbose_name="اعلان تغییر برنامه برای والدین",
    )

    reminder_enabled = models.BooleanField(
        default=False,
        verbose_name="یادآوری جلسه فعال باشد",
    )

    reminder_minutes_before = models.PositiveIntegerField(
        default=240,
        validators=[MinValueValidator(15), MaxValueValidator(10080)],
        verbose_name="فاصله یادآوری تا جلسه (دقیقه)",
    )

    reminder_note = models.CharField(
        max_length=500,
        blank=True,
        default="",
        verbose_name="متن تکمیلی یادآوری",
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
                condition=Q(capacity__gte=1),
                name="program_capacity_gte_1",
            ),
            models.CheckConstraint(
                condition=Q(age_min_months__gte=0),
                name="program_age_min_gte_0",
            ),
            models.CheckConstraint(
                condition=(
                    Q(age_max_months__isnull=True)
                    | Q(age_max_months__gte=F("age_min_months"))
                ),
                name="program_age_max_gte_min",
            ),
            models.CheckConstraint(
                condition=Q(tuition__gte=0),
                name="program_tuition_gte_0",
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
            self.age_max_months is not None
            and self.age_max_months < self.age_min_months
        ):
            errors["age_max_months"] = (
                "حداکثر سن نمی‌تواند کمتر از حداقل سن باشد."
            )

        if (
            self.schedule_type == self.ScheduleType.RECURRING
            and not self.weekdays
        ):
            errors["weekdays"] = (
                "برای خدمت تکرارشونده حداقل یک روز انتخاب کنید."
            )

        if (
            self.schedule_type == self.ScheduleType.ONE_TIME
            and self.repeat_mode
        ):
            errors["repeat_mode"] = (
                "برای خدمت تک‌جلسه‌ای روش ساخت جلسات نباید تعیین شود."
            )

        if (
            self.schedule_type == self.ScheduleType.ONE_TIME
            and self.session_count not in (None, 1)
        ):
            errors["session_count"] = (
                "تعداد جلسات خدمت تک‌جلسه‌ای باید ۱ باشد."
            )

        if (
            self.service_id
            and self.organization_id
            and self.service.organization_id != self.organization_id
        ):
            errors["service"] = "دسته‌بندی خدمات باید متعلق به همین مجموعه باشد."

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

        if (
            self.repeat_mode
            in {
                self.RepeatMode.COUNT,
                self.RepeatMode.OPEN,
            }
            and not self.session_count
        ):
            errors["session_count"] = (
                "برای این روش ساخت، تعداد جلسات الزامی است."
            )

        if (
            self.repeat_mode
            and self.session_count
            and self.session_count < 1
        ):
            errors["session_count"] = (
                "تعداد جلسات باید حداقل ۱ باشد."
            )

        if (
            self.repeat_mode
            and not self.weekdays
        ):
            errors["weekdays"] = (
                "برای روش ساخت جلسات حداقل یک روز هفته انتخاب کنید."
            )

        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return self.title

class ProgramSchedule(BaseModel):
    program = models.ForeignKey(
        Program,
        related_name="schedules",
        on_delete=models.CASCADE,
        verbose_name="برنامه",
    )

    weekdays = models.JSONField(
        default=list,
        blank=True,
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

    position = models.PositiveIntegerField(
        default=0,
        verbose_name="ترتیب",
    )

    class Meta:
        verbose_name = "سانس برنامه"
        verbose_name_plural = "سانس‌های برنامه"
        ordering = ("position", "id")
        constraints = [
            models.CheckConstraint(
                condition=Q(duration_minutes__gte=1),
                name="program_schedule_duration_gte_1",
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.program_id
            and self.program.schedule_type == Program.ScheduleType.RECURRING
            and not self.weekdays
        ):
            raise ValidationError({
                "weekdays": "برای سانس خدمت تکرارشونده حداقل یک روز هفته انتخاب کنید."
            })

    @property
    def display_title(self):
        return f"سانس {self.position + 1}"

    def __str__(self):
        return self.display_title
