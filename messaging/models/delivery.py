
from django.db import models
from django.db.models import Q

from core.models import BaseModel



class MessageDelivery(BaseModel):
    class Channel(models.TextChoices):
        IN_APP = "in_app", "داخل پنل"
        BALE = "bale", "بله"

    class Status(models.TextChoices):
        QUEUED = "queued", "در صف"
        SENT = "sent", "ارسال‌شده"
        FAILED = "failed", "ناموفق"

    message = models.ForeignKey(
        "messaging.Message",
        related_name="deliveries",
        on_delete=models.CASCADE,
        verbose_name="پیام",
    )

    user = models.ForeignKey(
        "accounts.User",
        related_name="message_deliveries",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        verbose_name="کاربر",
    )

    parent = models.ForeignKey(
        "crm.Parent",
        related_name="message_deliveries",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        verbose_name="والد",
    )

    channel = models.CharField(
        max_length=20,
        choices=Channel.choices,
        db_index=True,
        verbose_name="کانال",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.QUEUED,
        db_index=True,
        verbose_name="وضعیت",
    )

    run_key = models.CharField(
        max_length=80,
        verbose_name="شناسه نوبت ارسال",
    )

    parts = models.PositiveIntegerField(
        default=0,
        verbose_name="تعداد بخش‌ها",
    )

    error = models.TextField(
        blank=True,
        verbose_name="خطا",
    )

    sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان ارسال",
    )

    read_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان مطالعه",
    )

    class Meta:
        verbose_name = "تحویل پیام"
        verbose_name_plural = "تحویل پیام‌ها"

        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(
                        user__isnull=False,
                        parent__isnull=True,
                    )
                    |
                    Q(
                        user__isnull=True,
                        parent__isnull=False,
                    )
                ),
                name="message_delivery_one_recipient",
            ),

            models.UniqueConstraint(
                fields=[
                    "message",
                    "channel",
                    "user",
                    "run_key",
                ],
                condition=Q(
                    user__isnull=False
                ),
                name="unique_user_message_delivery",
            ),

            models.UniqueConstraint(
                fields=[
                    "message",
                    "channel",
                    "parent",
                    "run_key",
                ],
                condition=Q(
                    parent__isnull=False
                ),
                name="unique_parent_message_delivery",
            ),
        ]

    def __str__(self):
        return (
            f"{self.message_id} - "
            f"{self.channel} - "
            f"{self.status}"
        )