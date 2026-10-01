import uuid

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from core.models import BaseModel


def registration_receipt_path(
    instance,
    filename,
):
    return (
        f"registrations/"
        f"{instance.organization_id}/"
        f"{instance.code}/"
        f"{filename}"
    )


class Registration(BaseModel):
    class Status(models.TextChoices):
        PENDING_REVIEW = (
            "pending_review",
            "در انتظار بررسی",
        )

        CONFIRMED = (
            "confirmed",
            "ثبت‌نام قطعی",
        )

        REJECTED = (
            "rejected",
            "ثبت‌نام نشد",
        )

        CANCELLED = (
            "cancelled",
            "لغوشده",
        )

    class PaymentStatus(models.TextChoices):
        PENDING = (
            "pending",
            "در انتظار پرداخت",
        )

        RECEIPT_RECEIVED = (
            "receipt_received",
            "رسید دریافت شد؛ در انتظار تأیید حسابداری",
        )

        CONFIRMED = (
            "confirmed",
            "تأیید حسابداری",
        )

        REFUNDED = (
            "refunded",
            "بازپرداخت‌شده",
        )

    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="registrations",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    lead = models.ForeignKey(
        "crm.Lead",
        related_name="registrations",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="لید",
    )

    parent = models.ForeignKey(
        "crm.Parent",
        related_name="registrations",
        on_delete=models.PROTECT,
        verbose_name="والد",
    )

    child = models.ForeignKey(
        "crm.Child",
        related_name="registrations",
        on_delete=models.PROTECT,
        verbose_name="کودک",
    )

    service = models.ForeignKey(
        "operations.Service",
        related_name="registrations",
        on_delete=models.PROTECT,
        verbose_name="خدمت",
    )

    program = models.ForeignKey(
        "scheduling.Program",
        related_name="registrations",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        verbose_name="برنامه",
    )

    created_by = models.ForeignKey(
        "accounts.User",
        related_name="created_registrations",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="ثبت‌کننده",
    )

    code = models.CharField(
        max_length=20,
        unique=True,
        editable=False,
        db_index=True,
        verbose_name="کد ثبت‌نام",
    )
    
    public_operation_id = models.UUIDField(
        unique=True,
        null=True,
        blank=True,
        editable=False,
        verbose_name="شناسه درخواست عمومی",
    )

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING_REVIEW,
        db_index=True,
        verbose_name="وضعیت",
    )

    payment_status = models.CharField(
        max_length=30,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        db_index=True,
        verbose_name="وضعیت پرداخت",
    )

    receipt = models.FileField(
        upload_to=registration_receipt_path,
        null=True,
        blank=True,
        verbose_name="رسید",
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=0,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        verbose_name="مبلغ",
    )

    payment_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="تاریخ پرداخت",
    )

    note = models.TextField(
        blank=True,
        verbose_name="توضیحات",
    )

    confirmed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان قطعی‌شدن",
    )

    class Meta:
        verbose_name = "ثبت‌نام"
        verbose_name_plural = "ثبت‌نام‌ها"

        indexes = [
            models.Index(
                fields=[
                    "organization",
                    "status",
                ],
                name="registration_org_status_idx",
            ),

            models.Index(
                fields=[
                    "organization",
                    "payment_status",
                ],
                name="registration_org_pay_idx",
            ),
        ]

    def clean(self):
        super().clean()

        errors = {}

        if (
            self.parent_id
            and self.parent.organization_id
            != self.organization_id
        ):
            errors["parent"] = (
                "والد باید متعلق به همین مجموعه باشد."
            )

        if (
            self.child_id
            and self.child.organization_id
            != self.organization_id
        ):
            errors["child"] = (
                "کودک باید متعلق به همین مجموعه باشد."
            )

        if (
            self.child_id
            and self.parent_id
            and self.child.parent_id
            != self.parent_id
        ):
            errors["child"] = (
                "این کودک متعلق به والد انتخاب‌شده نیست."
            )

        if (
            self.service_id
            and self.service.organization_id
            != self.organization_id
        ):
            errors["service"] = (
                "دسته‌بندی خدمات باید متعلق به همین مجموعه باشد."
            )

        if (
            self.program_id
            and self.program.organization_id
            != self.organization_id
        ):
            errors["program"] = (
                "خدمت باید متعلق به همین مجموعه باشد."
            )

        if (
            self.lead_id
            and self.lead.organization_id
            != self.organization_id
        ):
            errors["lead"] = (
                "لید باید متعلق به همین مجموعه باشد."
            )

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        if not self.code:
            while True:
                code = (
                    "R"
                    + uuid.uuid4()
                    .hex[:8]
                    .upper()
                )

                if not Registration.objects.filter(
                    code=code
                ).exists():
                    self.code = code
                    break

        super().save(*args, **kwargs)

    def __str__(self):
        return self.code