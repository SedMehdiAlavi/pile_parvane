from django.db import models

from core.models.base import BaseModel


class AuditLog(BaseModel):
    class Action(models.TextChoices):
        CREATE = (
            "create",
            "ایجاد",
        )

        UPDATE = (
            "update",
            "ویرایش",
        )

        DELETE = (
            "delete",
            "حذف",
        )

        LOGIN = (
            "login",
            "ورود",
        )

        LOGOUT = (
            "logout",
            "خروج",
        )

        LOGIN_FAILED = (
            "login_failed",
            "ورود ناموفق",
        )

        APPROVE = (
            "approve",
            "تأیید",
        )

        REJECT = (
            "reject",
            "رد",
        )

        ACTIVATE = (
            "activate",
            "فعال‌سازی",
        )

        DEACTIVATE = (
            "deactivate",
            "غیرفعال‌سازی",
        )

        OVERRIDE = (
            "override",
            "Override",
        )

        SEND = (
            "send",
            "ارسال",
        )

        OTHER = (
            "other",
            "سایر",
        )


    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="audit_logs",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="مجموعه",
    )

    actor = models.ForeignKey(
        "accounts.User",
        related_name="audit_logs",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="کاربر",
    )


    action = models.CharField(
        max_length=30,
        choices=Action.choices,
        db_index=True,
        verbose_name="عملیات",
    )

    app_label = models.CharField(
        max_length=100,
        db_index=True,
        verbose_name="اپ",
    )

    model_name = models.CharField(
        max_length=100,
        db_index=True,
        verbose_name="مدل",
    )

    object_id = models.CharField(
        max_length=100,
        blank=True,
        default="",
        db_index=True,
        verbose_name="شناسه رکورد",
    )

    object_repr = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="عنوان رکورد",
    )


    message = models.TextField(
        blank=True,
        default="",
        verbose_name="شرح",
    )

    changes = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="تغییرات",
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

    request_method = models.CharField(
        max_length=10,
        blank=True,
        default="",
        verbose_name="متد درخواست",
    )


    class Meta:
        verbose_name = "لاگ تغییرات"
        verbose_name_plural = "لاگ تغییرات"

        ordering = [
            "-created_at",
        ]

        indexes = [
            models.Index(
                fields=[
                    "organization",
                    "created_at",
                ],
            ),
            models.Index(
                fields=[
                    "actor",
                    "created_at",
                ],
            ),
            models.Index(
                fields=[
                    "app_label",
                    "model_name",
                    "object_id",
                ],
            ),
        ]

        permissions = [
            (
                "view_security_logs",
                "Can view security logs",
            ),
        ]

    def __str__(self):
        return (
            f"{self.get_action_display()} "
            f"{self.app_label}.{self.model_name} "
            f"{self.object_id}"
        )