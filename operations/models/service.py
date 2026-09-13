from django.core.validators import MinValueValidator
from django.db import models
from core.models import BaseModel
from django.db.models import Q


class Service(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="services",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    title = models.CharField(
        max_length=200,
        verbose_name="عنوان خدمت",
    )

    description = models.TextField(
        verbose_name="توضیحات",
    )

    capacity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="ظرفیت پیش‌فرض",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="فعال",
    )
    
    registration_open = models.BooleanField(
        default=True,
        db_index=True,
        verbose_name="ثبت‌نام باز است",
    )

    class Meta:
        verbose_name = "خدمت"
        verbose_name_plural = "خدمات"

        constraints = [
            models.UniqueConstraint(
                fields=["organization", "title"],
                name="unique_service_title_per_organization",
            ),
            models.CheckConstraint(
                condition=Q(capacity__gte=1),
                name="service_capacity_gte_1",
            ),
        ]

    def __str__(self) -> str:
        return self.title