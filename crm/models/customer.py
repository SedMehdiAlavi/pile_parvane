from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

from core.models import BaseModel


phone_validator = RegexValidator(
    regex=r"^09[0-9]{9}$",
    message="شماره موبایل باید ۱۱ رقم و با 09 شروع شود.",
)


CONTACT_METHODS = {
    "whatsapp",
    "bale",
    "phone",
    "sms",
    "eitaa",
    "telegram",
    "instagram",
    "email",
}


def validate_contact_methods(value):
    if not isinstance(value, list):
        raise ValidationError(
            "روش‌های ارتباط باید به‌صورت لیست باشند."
        )

    invalid = [
        item
        for item in value
        if item not in CONTACT_METHODS
    ]

    if invalid:
        raise ValidationError(
            "یک یا چند روش ارتباط معتبر نیست."
        )


class Parent(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="parents",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    name = models.CharField(
        max_length=200,
        verbose_name="نام والد",
    )

    phone = models.CharField(
        max_length=11,
        validators=[phone_validator],
        verbose_name="شماره تماس اصلی",
    )

    phone2 = models.CharField(
        max_length=11,
        blank=True,
        validators=[phone_validator],
        verbose_name="شماره تماس دوم",
    )

    city = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="شهر",
    )

    contact_methods = models.JSONField(
        default=list,
        blank=True,
        validators=[validate_contact_methods],
        verbose_name="روش‌های ارتباط",
    )

    preferred_contact = models.CharField(
        max_length=30,
        blank=True,
        verbose_name="روش ارتباط ترجیحی",
    )

    messenger_id = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="شناسه پیام‌رسان",
    )

    note = models.TextField(
        blank=True,
        verbose_name="توضیحات",
    )

    class Meta:
        verbose_name = "والد"
        verbose_name_plural = "والدین"

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "organization",
                    "phone",
                ],
                name="unique_parent_phone_per_org",
            ),
        ]

        indexes = [
            models.Index(
                fields=[
                    "organization",
                    "name",
                ],
                name="parent_org_name_idx",
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.preferred_contact
            and self.preferred_contact
            not in CONTACT_METHODS
        ):
            raise ValidationError({
                "preferred_contact":
                    "روش ارتباط ترجیحی معتبر نیست."
            })

        if (
            self.preferred_contact
            and self.preferred_contact
            not in self.contact_methods
        ):
            raise ValidationError({
                "preferred_contact": (
                    "روش ارتباط ترجیحی باید در "
                    "روش‌های ارتباط انتخاب شده باشد."
                )
            })

    def __str__(self):
        return f"{self.name} - {self.phone}"


class Child(BaseModel):
    class Gender(models.TextChoices):
        MALE = "male", "پسر"
        FEMALE = "female", "دختر"
        OTHER = "other", "سایر"

    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="children",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    parent = models.ForeignKey(
        Parent,
        related_name="children",
        on_delete=models.PROTECT,
        verbose_name="والد",
    )

    name = models.CharField(
        max_length=200,
        verbose_name="نام کودک",
    )

    birth_date = models.DateField(
        verbose_name="تاریخ تولد",
    )

    gender = models.CharField(
        max_length=10,
        choices=Gender.choices,
        blank=True,
        verbose_name="جنسیت",
    )

    concern = models.TextField(
        blank=True,
        verbose_name="توضیحات و دغدغه",
    )

    class Meta:
        verbose_name = "کودک"
        verbose_name_plural = "کودکان"

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "parent",
                    "name",
                    "birth_date",
                ],
                name="unique_child_per_parent",
            ),
        ]

        indexes = [
            models.Index(
                fields=[
                    "organization",
                    "name",
                ],
                name="child_org_name_idx",
            ),
        ]

    def clean(self):
        super().clean()

        if (
            self.parent_id
            and self.organization_id
            and self.parent.organization_id
            != self.organization_id
        ):
            raise ValidationError({
                "parent":
                    "والد باید متعلق به همین مجموعه باشد."
            })

    def __str__(self):
        return self.name