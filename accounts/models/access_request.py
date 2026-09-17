import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from core.models import BaseModel
from .user import mobile_validator


OPEN_ACCESS_REQUEST_STATUSES = [
    "pending_email",
    "email_send_failed",
    "pending_approval",
]


class AccessRequest(BaseModel):
    class Status(models.TextChoices):
        PENDING_EMAIL = (
            "pending_email",
            "در انتظار تأیید ایمیل",
        )

        EMAIL_SEND_FAILED = (
            "email_send_failed",
            "ارسال ایمیل ناموفق",
        )

        PENDING_APPROVAL = (
            "pending_approval",
            "در انتظار تأیید مدیر",
        )

        APPROVED = (
            "approved",
            "تأییدشده",
        )

        REJECTED = (
            "rejected",
            "ردشده",
        )

    class EmailDeliveryStatus(
        models.TextChoices
    ):
        NONE = (
            "none",
            "ارسال نشده",
        )

        SENDING = (
            "sending",
            "در حال ارسال",
        )

        SENT = (
            "sent",
            "ارسال‌شده",
        )

        FAILED = (
            "failed",
            "ناموفق",
        )


    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="access_requests",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    public_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        db_index=True,
        verbose_name="شناسه عمومی درخواست",
    )

    operation_id = models.UUIDField(
        unique=True,
        db_index=True,
        verbose_name="شناسه عملیات",
    )

    name = models.CharField(
        max_length=150,
        verbose_name="نام و نام خانوادگی",
    )

    username = models.CharField(
        max_length=150,
        verbose_name="نام کاربری",
    )

    email = models.EmailField(
        verbose_name="ایمیل",
    )

    mobile = models.CharField(
        max_length=11,
        validators=[
            mobile_validator,
        ],
        verbose_name="شماره موبایل",
    )

    position = models.CharField(
        max_length=150,
        blank=True,
        default="",
        verbose_name="سمت پیشنهادی",
    )

    password_hash = models.CharField(
        max_length=255,
        verbose_name="هش رمز عبور",
    )


    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING_EMAIL,
        db_index=True,
        verbose_name="وضعیت",
    )

    email_verified_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان تأیید ایمیل",
    )


    otp_hash = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="هش کد ایمیل",
    )

    otp_expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="انقضای کد",
    )

    failed_attempts = models.PositiveSmallIntegerField(
        default=0,
        verbose_name="تلاش ناموفق",
    )


    last_code_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="آخرین ارسال کد",
    )

    next_code_send_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان مجاز ارسال بعدی",
    )

    send_window_started_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="شروع بازه ارسال",
    )

    send_count = models.PositiveSmallIntegerField(
        default=0,
        verbose_name="تعداد ارسال در بازه",
    )


    email_delivery_status = models.CharField(
        max_length=20,
        choices=EmailDeliveryStatus.choices,
        default=EmailDeliveryStatus.NONE,
        db_index=True,
        verbose_name="وضعیت ارسال ایمیل",
    )

    email_error = models.TextField(
        blank=True,
        default="",
        verbose_name="خطای ارسال ایمیل",
    )


    reviewed_by = models.ForeignKey(
        "accounts.User",
        related_name="reviewed_access_requests",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="بررسی‌کننده",
    )

    reviewed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان بررسی",
    )

    approved_user = models.OneToOneField(
        "accounts.User",
        related_name="access_request",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="کاربر ساخته‌شده",
    )

    review_note = models.TextField(
        blank=True,
        default="",
        verbose_name="توضیحات بررسی",
    )


    class Meta:
        verbose_name = "درخواست دسترسی"
        verbose_name_plural = "درخواست‌های دسترسی"

        ordering = [
            "-created_at",
        ]

        indexes = [
            models.Index(
                fields=[
                    "organization",
                    "status",
                ],
            ),
            models.Index(
                fields=[
                    "email",
                    "status",
                ],
            ),
        ]

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "username",
                ],
                condition=Q(
                    status__in=(
                        OPEN_ACCESS_REQUEST_STATUSES
                    )
                ),
                name=(
                    "unique_open_access_request_username"
                ),
            ),

            models.UniqueConstraint(
                fields=[
                    "email",
                ],
                condition=Q(
                    status__in=(
                        OPEN_ACCESS_REQUEST_STATUSES
                    )
                ),
                name=(
                    "unique_open_access_request_email"
                ),
            ),

            models.UniqueConstraint(
                fields=[
                    "mobile",
                ],
                condition=Q(
                    status__in=(
                        OPEN_ACCESS_REQUEST_STATUSES
                    )
                ),
                name=(
                    "unique_open_access_request_mobile"
                ),
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.reviewed_by_id
            and not self.reviewed_by.is_superuser
            and self.reviewed_by.organization_id
            != self.organization_id
        ):
            raise ValidationError({
                "reviewed_by":
                    "بررسی‌کننده باید متعلق به همین مجموعه باشد."
            })

        if (
            self.approved_user_id
            and self.approved_user.organization_id
            != self.organization_id
        ):
            raise ValidationError({
                "approved_user":
                    "کاربر ساخته‌شده باید متعلق به همین مجموعه باشد."
            })

    @property
    def email_verified(self):
        return bool(
            self.email_verified_at
        )

    def __str__(self):
        return (
            f"{self.username} - "
            f"{self.get_status_display()}"
        )