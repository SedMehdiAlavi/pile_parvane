from django.db import models
from core.models import BaseModel

class OrganizationInstructor(BaseModel):
    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="instructor_memberships",
        on_delete=models.CASCADE,
        verbose_name="مجموعه",
    )

    instructor = models.ForeignKey(
        "operations.Instructor",
        related_name="organization_memberships",
        on_delete=models.CASCADE,
        verbose_name="مربی",
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="همکاری فعال",
    )

    class Meta:
        verbose_name = "همکاری مربی با مجموعه"
        verbose_name_plural = "همکاری‌های مربیان با مجموعه‌ها"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "instructor"],
                name="unique_instructor_per_organization",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.instructor} - {self.organization}"