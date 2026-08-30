from django.core.validators import MinValueValidator
from django.db import models
from core.models import BaseModel
from django.db.models import Q

class Room(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="rooms",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )

    title = models.CharField(
        max_length=200,
        verbose_name="عنوان اتاق",
    )

    capacity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="ظرفیت",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="فعال",
    )

    class Meta:
        verbose_name = "اتاق"
        verbose_name_plural = "اتاق‌ها"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "title"],
                name="unique_room_title_per_organization",
            ),
            models.CheckConstraint(
                condition=Q(capacity__gte=1),
                name="room_capacity_gte_1",
            ),
        ]

    def __str__(self) -> str:
        return self.title