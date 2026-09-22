from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from core.models import BaseModel


class FollowUp(BaseModel):
    class Status(models.TextChoices):
        OPEN = "open", "باز"
        DONE = "done", "انجام‌شده"
        CANCELLED = "cancelled", "لغوشده"

    class Priority(models.TextChoices):
        NORMAL = "normal", "عادی"
        HIGH = "high", "مهم"
        URGENT = "urgent", "فوری"

    organization = models.ForeignKey(
        "organizations.Organization",
        related_name="follow_ups",
        on_delete=models.PROTECT,
        verbose_name="مجموعه",
    )
    title = models.CharField(
        max_length=250,
        verbose_name="عنوان پیگیری",
    )
    due_at = models.DateTimeField(
        db_index=True,
        verbose_name="زمان سررسید",
    )
    assigned_to = models.ForeignKey(
        "accounts.User",
        related_name="assigned_follow_ups",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="مسئول پیگیری",
    )
    created_by = models.ForeignKey(
        "accounts.User",
        related_name="created_follow_ups",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="ایجادکننده",
    )
    completed_by = models.ForeignKey(
        "accounts.User",
        related_name="completed_follow_ups",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        verbose_name="انجام‌دهنده",
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="زمان انجام",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
        verbose_name="وضعیت",
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.NORMAL,
        db_index=True,
        verbose_name="اولویت",
    )
    note = models.TextField(
        blank=True,
        verbose_name="توضیح",
    )
    notify = models.BooleanField(
        default=True,
        verbose_name="یادآوری فعال باشد",
    )
    is_primary_for_lead = models.BooleanField(
        default=False,
        verbose_name="پیگیری اصلی لید",
    )

    lead = models.ForeignKey(
        "crm.Lead",
        related_name="follow_ups",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        verbose_name="لید مرتبط",
    )
    registration = models.ForeignKey(
        "crm.Registration",
        related_name="follow_ups",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        verbose_name="ثبت‌نام مرتبط",
    )
    parent = models.ForeignKey(
        "crm.Parent",
        related_name="follow_ups",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        verbose_name="والد مرتبط",
    )
    child = models.ForeignKey(
        "crm.Child",
        related_name="follow_ups",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        verbose_name="کودک مرتبط",
    )

    class Meta:
        verbose_name = "پیگیری"
        verbose_name_plural = "پیگیری‌ها"
        ordering = ["due_at", "id"]
        indexes = [
            models.Index(
                fields=["organization", "status", "due_at"],
                name="followup_org_status_due_idx",
            ),
            models.Index(
                fields=["organization", "assigned_to", "due_at"],
                name="followup_org_owner_due_idx",
            ),
            models.Index(
                fields=["lead", "status", "due_at"],
                name="followup_lead_status_due_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["lead"],
                condition=models.Q(
                    is_primary_for_lead=True,
                    status="open",
                ),
                name="unique_open_primary_followup_per_lead",
            ),
        ]

    def clean(self):
        super().clean()
        errors = {}

        related = [
            self.lead,
            self.registration,
            self.parent,
            self.child,
        ]
        related = [obj for obj in related if obj is not None]

        if len(related) > 1:
            errors["lead"] = (
                "هر پیگیری فقط می‌تواند به یک پرونده مرتبط باشد."
            )

        for obj in related:
            if (
                self.organization_id
                and obj.organization_id != self.organization_id
            ):
                errors["organization"] = (
                    "پرونده مرتبط باید متعلق به همین مجموعه باشد."
                )
                break

        if (
            self.assigned_to_id
            and not self.assigned_to.is_superuser
            and self.assigned_to.organization_id != self.organization_id
        ):
            errors["assigned_to"] = (
                "مسئول پیگیری باید متعلق به همین مجموعه باشد."
            )

        if (
            self.status == self.Status.DONE
            and self.completed_at is None
        ):
            errors["completed_at"] = (
                "برای پیگیری انجام‌شده زمان انجام باید ثبت شود."
            )

        if (
            self.status != self.Status.DONE
            and self.completed_at is not None
        ):
            errors["completed_at"] = (
                "زمان انجام فقط برای پیگیری انجام‌شده معتبر است."
            )

        if self.is_primary_for_lead and not self.lead_id:
            errors["is_primary_for_lead"] = (
                "پیگیری اصلی باید به یک لید متصل باشد."
            )

        if errors:
            raise ValidationError(errors)

    @property
    def entity_type(self):
        if self.lead_id:
            return "lead"
        if self.registration_id:
            return "registration"
        if self.parent_id:
            return "parent"
        if self.child_id:
            return "child"
        return "general"

    @property
    def entity_id(self):
        for field in ("lead_id", "registration_id", "parent_id", "child_id"):
            value = getattr(self, field)
            if value:
                return value
        return None

    @property
    def entity_label(self):
        if self.lead_id:
            return self.lead.full_name
        if self.registration_id:
            return f"ثبت‌نام {self.registration.code}"
        if self.child_id:
            return self.child.name
        if self.parent_id:
            return self.parent.name
        return "پیگیری عمومی"

    @property
    def due_state(self):
        if self.status == self.Status.DONE:
            return "done"
        if self.status == self.Status.CANCELLED:
            return "cancelled"

        now = timezone.now()
        if self.due_at < now:
            return "overdue"

        tz_name = getattr(self.organization, "timezone", settings.TIME_ZONE)
        try:
            tz = ZoneInfo(tz_name)
        except Exception:
            tz = timezone.get_current_timezone()

        if self.due_at.astimezone(tz).date() == now.astimezone(tz).date():
            return "today"
        return "upcoming"

    def __str__(self):
        return self.title
