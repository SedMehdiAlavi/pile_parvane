from django.db import models

from core.models.base import BaseModel


class SecurityEvent(BaseModel):
    class EventType(models.TextChoices):
        LOGIN_SUCCESS = (
            "login_success",
            "ورود موفق",
        )

        LOGIN_FAILED = (
            "login_failed",
            "ورود ناموفق",
        )

        LOGOUT = (
            "logout",
            "خروج",
        )

        PASSWORD_RESET_REQUESTED = (
            "password_reset_requested",
            "درخواست بازیابی رمز",
        )

        PASSWORD_RESET_VERIFIED = (
            "password_reset_verified",
            "تأیید بازیابی رمز",
        )

        PASSWORD_CHANGED = (
            "password_changed",
            "تغییر رمز",
        )

        EMAIL_VERIFIED = (
            "email_verified",
            "تأیید ایمیل",
        )

        ACCESS_REQUEST_APPROVED = (
            "access_request_approved",
            "تأیید درخواست دسترسی",
        )

        ACCESS_REQUEST_REJECTED = (
            "access_request_rejected",
            "رد درخواست دسترسی",
        )

        PERMISSION_CHANGED = (
            "permission_changed",
            "تغییر دسترسی",
        )

        ACCOUNT_ACTIVATED = (
            "account_activated",
            "فعال‌سازی حساب",
        )

        ACCOUNT_DEACTIVATED = (
            "account_deactivated",
            "غیرفعال‌سازی حساب",
        )

        RATE_LIMITED = (
            "rate_limited",
            "محدودسازی درخواست",
        )

        OTHER = (
            "other",
            "سایر",
        )


    class Severity(models.TextChoices):
        INFO = (
            "info",
            "اطلاعاتی",
        )

        WARNING = (
            "warning",
            "هشدار",
        )

        CRITICAL = (
            "critical",
            "بحرانی",
        )


    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="security_events",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="مجموعه",
    )

    actor = models.ForeignKey(
        "accounts.User",
        related_name="security_events",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="کاربر عامل",
    )

    target_user = models.ForeignKey(
        "accounts.User",
        related_name="security_events_as_target",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="کاربر هدف",
    )


    event_type = models.CharField(
        max_length=50,
        choices=EventType.choices,
        db_index=True,
        verbose_name="نوع رویداد",
    )

    severity = models.CharField(
        max_length=20,
        choices=Severity.choices,
        default=Severity.INFO,
        db_index=True,
        verbose_name="شدت",
    )


    identifier = models.CharField(
        max_length=255,
        blank=True,
        default="",
        db_index=True,
        verbose_name="شناسه",
    )

    message = models.TextField(
        blank=True,
        default="",
        verbose_name="شرح",
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="اطلاعات تکمیلی",
    )


    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        db_index=True,
        verbose_name="IP",
    )

    user_agent = models.TextField(
        blank=True,
        default="",
        verbose_name="User Agent",
    )

    request_path = models.CharField(
        max_length=500,
        blank=True,
        default="",
        verbose_name="مسیر درخواست",
    )


    class Meta:
        verbose_name = "رویداد امنیتی"
        verbose_name_plural = "رویدادهای امنیتی"

        ordering = [
            "-created_at",
        ]

        indexes = [
            models.Index(
                fields=[
                    "event_type",
                    "created_at",
                ],
            ),
            models.Index(
                fields=[
                    "severity",
                    "created_at",
                ],
            ),
            models.Index(
                fields=[
                    "organization",
                    "created_at",
                ],
            ),
            models.Index(
                fields=[
                    "ip_address",
                    "created_at",
                ],
            ),
        ]

    def __str__(self):
        return (
            f"{self.get_event_type_display()} "
            f"- {self.created_at}"
        )