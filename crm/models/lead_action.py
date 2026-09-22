from django.db import models

from core.models import BaseModel


class LeadAction(BaseModel):
    class Type(models.TextChoices):
        CREATED = "created", "ایجاد لید"
        UPDATED = "updated", "ویرایش لید"
        STATUS_CHANGED = "status_changed", "تغییر وضعیت"
        ASSIGNED = "assigned", "تغییر مسئول پیگیری"
        FOLLOW_UP_CREATED = "follow_up_created", "ایجاد پیگیری"
        FOLLOW_UP_UPDATED = "follow_up_updated", "ویرایش پیگیری"
        FOLLOW_UP_ATTACHED = "follow_up_attached", "اتصال پیگیری"
        FOLLOW_UP_DETACHED = "follow_up_detached", "جداسازی پیگیری"
        FOLLOW_UP_DONE = "follow_up_done", "انجام پیگیری"
        FOLLOW_UP_REOPENED = "follow_up_reopened", "بازگشایی پیگیری"
        FOLLOW_UP_CANCELLED = "follow_up_cancelled", "لغو پیگیری"
        CONVERSION = "conversion", "تبدیل به ثبت‌نام"
        NOTE = "note", "ثبت اقدام/یادداشت"

    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="lead_actions",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )
    lead = models.ForeignKey(
        "crm.Lead",
        related_name="actions",
        on_delete=models.CASCADE,
        verbose_name="لید",
    )
    action_type = models.CharField(
        max_length=40,
        choices=Type.choices,
        db_index=True,
        verbose_name="نوع اقدام",
    )
    description = models.TextField(
        blank=True,
        verbose_name="شرح اقدام",
    )
    result = models.CharField(
        max_length=250,
        blank=True,
        verbose_name="نتیجه",
    )
    next_action = models.CharField(
        max_length=250,
        blank=True,
        verbose_name="اقدام بعدی",
    )
    actor = models.ForeignKey(
        "accounts.User",
        related_name="lead_actions",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="کاربر",
    )
    follow_up = models.ForeignKey(
        "crm.FollowUp",
        related_name="lead_actions",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="پیگیری مرتبط",
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="جزئیات فنی",
    )

    class Meta:
        verbose_name = "تاریخچه اقدام لید"
        verbose_name_plural = "تاریخچه اقدامات لید"
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(
                fields=["lead", "created_at"],
                name="leadaction_lead_created_idx",
            ),
            models.Index(
                fields=["organization", "created_at"],
                name="leadaction_org_created_idx",
            ),
        ]

    def __str__(self):
        return f"{self.lead} - {self.get_action_type_display()}"
