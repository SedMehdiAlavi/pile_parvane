from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from core.models import BaseModel


mobile_validator = RegexValidator(
    regex=r"^09[0-9]{9}$",
    message="شماره موبایل باید ۱۱ رقم و با 09 شروع شود.",
)


LEAD_NEEDS = (
    "مشاوره",
    "ارزیابی روان‌شناسی",
    "بازی‌درمانی",
    "دوره",
    "کارگاه",
    "مادر و کودک",
    "موسیقی",
    "تقویت توجه و تمرکز",
    "تقویت مهارت حرکتی",
    "استقلال و مسئولیت‌پذیری",
    "تایم صبح",
    "سایر",
)

DEFAULT_LEAD_TAGS = (
    "نیازمند تماس فوری",
    "نیازمند مشاوره",
    "نیازمند ارزیابی",
    "حساس به قیمت",
    "منتظر تصمیم خانواده",
    "پیگیری پس از حقوق",
    "کودک دوم",
    "معرفی‌شده توسط والد",
    "اولویت بالا",
)


def validate_string_list(value):
    if not isinstance(value, list):
        raise ValidationError("مقدار باید به‌صورت فهرست باشد.")

    if len(value) > 30:
        raise ValidationError("حداکثر ۳۰ مورد قابل ثبت است.")

    seen = set()
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ValidationError("همه موارد باید متن غیرخالی باشند.")
        normalized = item.strip()
        if len(normalized) > 100:
            raise ValidationError("طول هر مورد حداکثر ۱۰۰ نویسه است.")
        if normalized in seen:
            raise ValidationError("موارد تکراری مجاز نیستند.")
        seen.add(normalized)


class Lead(BaseModel):
    class Status(models.TextChoices):
        NEW = "new", "جدید"
        CONTACTED = "contacted", "تماس گرفته‌شده"
        FOLLOW_UP = "follow_up", "نیازمند پیگیری"
        CONVERTED = "converted", "تبدیل‌شده"
        LOST = "lost", "ازدست‌رفته"
        FORM_SUBMITTED = "form_submitted", "فرم تکمیل شد"

    class Source(models.TextChoices):
        PHONE = "phone", "تماس تلفنی"
        WHATSAPP = "whatsapp", "واتساپ"
        INSTAGRAM = "instagram", "اینستاگرام"
        WEBSITE = "website", "وب‌سایت"
        REFERRAL = "referral", "معرفی"
        WALK_IN = "walk_in", "مراجعه حضوری"
        OTHER = "other", "سایر"

    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="leads",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    interested_service = models.ForeignKey(
        "operations.Service",
        related_name="interested_leads",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        verbose_name="خدمت موردعلاقه",
    )

    assigned_to = models.ForeignKey(
        "accounts.User",
        related_name="assigned_leads",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="مسئول پیگیری",
    )
    
    parent = models.ForeignKey(
        "crm.Parent",
        related_name="leads",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="والد",
    )

    child = models.ForeignKey(
        "crm.Child",
        related_name="leads",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="کودک",
    )

    full_name = models.CharField(
        max_length=200,
        verbose_name="نام و نام خانوادگی",
    )

    mobile = models.CharField(
        max_length=11,
        validators=[mobile_validator],
        verbose_name="شماره موبایل",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
        verbose_name="وضعیت",
    )

    source = models.CharField(
        max_length=20,
        choices=Source.choices,
        verbose_name="منبع آشنایی",
    )

    next_follow_up_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان پیگیری بعدی",
    )

    subject = models.CharField(
        max_length=250,
        blank=True,
        verbose_name="خلاصه درخواست یا دغدغه",
    )

    needs = models.JSONField(
        default=list,
        blank=True,
        validators=[validate_string_list],
        verbose_name="نیازها",
    )

    tags = models.JSONField(
        default=list,
        blank=True,
        validators=[validate_string_list],
        verbose_name="برچسب‌ها",
    )

    next_action = models.CharField(
        max_length=250,
        blank=True,
        verbose_name="اقدام بعدی",
    )

    notes = models.TextField(
        blank=True,
        verbose_name="یادداشت",
    )

    class Meta:
        verbose_name = "سرنخ"
        verbose_name_plural = "سرنخ‌ها"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "mobile"],
                name="unique_lead_mobile_per_organization",
            ),
        ]
        indexes = [
            models.Index(
                fields=["organization", "status"],
                name="lead_org_status_idx",
            ),
            models.Index(
                fields=["organization", "next_follow_up_at"],
                name="lead_org_followup_idx",
            ),
        ]

    def clean(self) -> None:
        super().clean()
        errors = {}

        if (
            self.organization_id
            and self.interested_service_id
            and self.interested_service.organization_id
            != self.organization_id
        ):
            errors["interested_service"] = (
                "دسته‌بندی خدمات باید متعلق به همین مجموعه باشد."
            )

        if (
            self.organization_id
            and self.assigned_to_id
            and not self.assigned_to.is_superuser
            and self.assigned_to.organization_id
            != self.organization_id
        ):
            errors["assigned_to"] = (
                "مسئول پیگیری باید متعلق به همین مجموعه باشد."
            )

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
            self.parent_id
            and self.child_id
            and self.child.parent_id != self.parent_id
        ):
            errors["child"] = (
                "کودک متعلق به والد انتخاب‌شده نیست."
            )
                
        # JSONField values may arrive with surrounding whitespace.
        self.needs = [item.strip() for item in (self.needs or [])]
        self.tags = [item.strip() for item in (self.tags or [])]

        try:
            validate_string_list(self.needs)
        except ValidationError as exc:
            errors["needs"] = exc.messages

        try:
            validate_string_list(self.tags)
        except ValidationError as exc:
            errors["tags"] = exc.messages

        if errors:
            raise ValidationError(errors)

    def __str__(self) -> str:
        return f"{self.full_name} - {self.mobile}"