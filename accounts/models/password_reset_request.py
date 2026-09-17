import uuid

from django.db import models

from core.models import BaseModel


class PasswordResetRequest(BaseModel):
    class Status(models.TextChoices):
        PENDING = (
            "pending",
            "در انتظار تأیید",
        )

        VERIFIED = (
            "verified",
            "تأییدشده",
        )

        USED = (
            "used",
            "استفاده‌شده",
        )

        INVALIDATED = (
            "invalidated",
            "باطل‌شده",
        )

    class EmailDeliveryStatus(
        models.TextChoices
    ):
        NONE = (
            "none",
            "ارسال نشده",
        )

        SENT = (
            "sent",
            "ارسال‌شده",
        )

        FAILED = (
            "failed",
            "ناموفق",
        )


    public_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        db_index=True,
        verbose_name="شناسه عمومی",
    )

    operation_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
        db_index=True,
        verbose_name="شناسه عملیات",
    )

    requested_email = models.EmailField(
        db_index=True,
        verbose_name="ایمیل درخواست‌شده",
    )

    user = models.ForeignKey(
        "accounts.User",
        related_name="password_reset_requests",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="کاربر",
    )


    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
        verbose_name="وضعیت",
    )


    otp_hash = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="هش کد تأیید",
    )

    otp_expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="انقضای کد",
    )

    failed_attempts = models.PositiveSmallIntegerField(
        default=0,
        verbose_name="تلاش‌های ناموفق",
    )


    verified_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان تأیید",
    )

    reset_expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="انقضای مجوز تغییر رمز",
    )

    used_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان استفاده",
    )


    last_code_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="آخرین ارسال کد",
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
        verbose_name="خطای ارسال",
    )


    requested_ip = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name="IP درخواست‌کننده",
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


    class Meta:
        verbose_name = "درخواست بازیابی رمز"
        verbose_name_plural = (
            "درخواست‌های بازیابی رمز"
        )

        ordering = [
            "-created_at",
        ]

        indexes = [
            models.Index(
                fields=[
                    "requested_email",
                    "created_at",
                ],
            ),

            models.Index(
                fields=[
                    "user",
                    "status",
                ],
            ),
        ]

    def __str__(self):
        return (
            f"{self.requested_email} - "
            f"{self.get_status_display()}"
        )