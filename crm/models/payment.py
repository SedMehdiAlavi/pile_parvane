from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from core.models import BaseModel


class Payment(BaseModel):
    class Method(models.TextChoices):
        CARD_TO_CARD = (
            "card_to_card",
            "کارت‌به‌کارت",
        )
        CASH = (
            "cash",
            "نقدی",
        )
        POS = (
            "pos",
            "کارت‌خوان",
        )
        ONLINE = (
            "online",
            "آنلاین",
        )
        OTHER = (
            "other",
            "سایر",
        )

    class Status(models.TextChoices):
        CONFIRMED = (
            "confirmed",
            "تأییدشده",
        )
        REFUNDED = (
            "refunded",
            "بازپرداخت‌شده",
        )

    registration = models.ForeignKey(
        "crm.Registration",
        related_name="payments",
        on_delete=models.PROTECT,
        verbose_name="ثبت‌نام",
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        validators=[MinValueValidator(0)],
        verbose_name="مبلغ",
    )

    date = models.DateField(
        verbose_name="تاریخ پرداخت",
    )

    method = models.CharField(
        max_length=30,
        choices=Method.choices,
        default=Method.CARD_TO_CARD,
        verbose_name="روش پرداخت",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.CONFIRMED,
        db_index=True,
        verbose_name="وضعیت",
    )

    receipt = models.FileField(
        upload_to="payments/%Y/%m/",
        null=True,
        blank=True,
        verbose_name="رسید",
    )

    note = models.TextField(
        blank=True,
        verbose_name="توضیحات",
    )

    created_by = models.ForeignKey(
        "accounts.User",
        related_name="created_payments",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="ثبت‌کننده",
    )

    class Meta:
        verbose_name = "پرداخت"
        verbose_name_plural = "پرداخت‌ها"

        indexes = [
            models.Index(
                fields=[
                    "registration",
                    "status",
                ],
                name="payment_reg_status_idx",
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.created_by_id
            and not self.created_by.is_superuser
            and self.created_by.organization_id
            != self.registration.organization_id
        ):
            raise ValidationError({
                "created_by":
                    "ثبت‌کننده متعلق به مجموعه ثبت‌نام نیست."
            })

    def __str__(self):
        return (
            f"{self.registration.code} - "
            f"{self.amount}"
        )