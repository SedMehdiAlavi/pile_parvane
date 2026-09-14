import uuid

from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from core.models import BaseModel


class Message(BaseModel):
    class Priority(models.TextChoices):
        NORMAL = "normal", "عادی"
        IMPORTANT = "important", "مهم"
        URGENT = "urgent", "فوری"

    class Audience(models.TextChoices):
        USERS = "users", "کاربران"
        PARENTS = "parents", "والدین"

    class RecipientMode(models.TextChoices):
        SELECTED = "selected", "انتخاب‌شده"
        GROUP = "group", "نقش"
        ALL = "all", "همه"
        PROGRAM = "program", "والدین یک برنامه"

    class ScheduleType(models.TextChoices):
        NOW = "now", "همین حالا"
        ONCE = "once", "یک‌بار"
        DAILY = "daily", "روزانه"
        WEEKLY = "weekly", "هفتگی"
        MONTHLY = "monthly", "ماهانه"

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار ارسال"
        SCHEDULED = "scheduled", "زمان‌بندی‌شده"
        SENT = "sent", "ارسال‌شده"

    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="messages",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    sender = models.ForeignKey(
        "accounts.User",
        related_name="sent_messages",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="فرستنده",
    )

    title = models.CharField(
        max_length=250,
        verbose_name="عنوان",
    )

    body = models.TextField(
        verbose_name="متن",
    )

    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.NORMAL,
        db_index=True,
        verbose_name="اولویت",
    )

    audience = models.CharField(
        max_length=20,
        choices=Audience.choices,
        default=Audience.USERS,
        db_index=True,
        verbose_name="نوع مخاطب",
    )

    recipient_mode = models.CharField(
        max_length=20,
        choices=RecipientMode.choices,
        default=RecipientMode.SELECTED,
        verbose_name="روش انتخاب مخاطب",
    )

    recipient_users = models.ManyToManyField(
        "accounts.User",
        related_name="targeted_messages",
        blank=True,
        verbose_name="کاربران",
    )

    recipient_parents = models.ManyToManyField(
        "crm.Parent",
        related_name="targeted_messages",
        blank=True,
        verbose_name="والدین",
    )

    group = models.ForeignKey(
        Group,
        related_name="messages",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="نقش",
    )

    program = models.ForeignKey(
        "scheduling.Program",
        related_name="messages",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="برنامه",
    )

    channel_in_app = models.BooleanField(
        default=True,
        verbose_name="داخل پنل",
    )

    channel_bale = models.BooleanField(
        default=False,
        verbose_name="بله",
    )

    schedule_type = models.CharField(
        max_length=20,
        choices=ScheduleType.choices,
        default=ScheduleType.NOW,
        verbose_name="نوع زمان‌بندی",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
        verbose_name="وضعیت",
    )

    scheduled_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان شروع",
    )

    next_run_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        verbose_name="ارسال بعدی",
    )

    repeat_until = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="تکرار تا",
    )

    last_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="آخرین ارسال",
    )

    related_type = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="نوع ارتباط",
    )

    related_id = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="شناسه مرتبط",
    )

    operation_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        verbose_name="شناسه عملیات",
    )

    class Meta:
        verbose_name = "پیام"
        verbose_name_plural = "پیام‌ها"

        ordering = [
            "-created_at",
        ]

        indexes = [
            models.Index(
                fields=[
                    "organization",
                    "status",
                ],
                name="message_org_status_idx",
            ),
            models.Index(
                fields=[
                    "status",
                    "next_run_at",
                ],
                name="message_next_run_idx",
            ),
        ]

    def clean(self):
        super().clean()

        errors = {}

        if (
            not self.channel_in_app
            and not self.channel_bale
        ):
            errors["channel_in_app"] = (
                "حداقل یک کانال ارسال باید انتخاب شود."
            )

        if (
            self.audience
            == self.Audience.PARENTS
            and self.channel_in_app
        ):
            errors["channel_in_app"] = (
                "والدین حساب پنل ندارند؛ "
                "کانال داخل پنل برای والدین قابل استفاده نیست."
            )

        if (
            self.recipient_mode
            == self.RecipientMode.GROUP
            and self.audience
            != self.Audience.USERS
        ):
            errors["recipient_mode"] = (
                "ارسال بر اساس نقش فقط برای کاربران است."
            )

        if (
            self.recipient_mode
            == self.RecipientMode.PROGRAM
            and self.audience
            != self.Audience.PARENTS
        ):
            errors["recipient_mode"] = (
                "ارسال بر اساس برنامه فقط برای والدین است."
            )

        if (
            self.schedule_type
            != self.ScheduleType.NOW
            and not self.scheduled_at
        ):
            errors["scheduled_at"] = (
                "زمان شروع ارسال الزامی است."
            )

        if (
            self.repeat_until
            and self.scheduled_at
            and self.repeat_until
            < self.scheduled_at
        ):
            errors["repeat_until"] = (
                "زمان پایان تکرار نمی‌تواند قبل از شروع باشد."
            )

        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.title
