from django.core.management.base import (
    BaseCommand,
)

from operations.models import ProgramType
from organizations.models import Organization


DEFAULT_TYPES = [
    "دوره کودک مستقل",
    "دوره مادر و کودک",
    "کارگاه تک جلسه",
    "بازی‌درمانی اضطراب جدایی",
    "بازی‌درمانی ورود تدریجی به کلاس",
    "بازی‌درمانی دیگر",
    "موسیقی خصوصی",
    "موسیقی",
    "مشاوره مدیرموسس",
    "ثبت‌نام تایم صبح",
    "جلسه داخلی",
    "دوره",
    "کارگاه",
    "مادر و کودک",
    "مشاوره",
    "ارزیابی روان‌شناسی",
    "تایم صبح",
    "سایر",
]


class Command(BaseCommand):
    help = (
        "ایجاد نوع‌های پیش‌فرض برنامه"
    )

    def handle(
        self,
        *args,
        **options,
    ):
        for organization in (
            Organization.objects.all()
        ):
            for index, name in enumerate(
                DEFAULT_TYPES
            ):
                ProgramType.objects.get_or_create(
                    organization=organization,
                    name=name,
                    defaults={
                        "sort_order":
                            index,
                        "is_active":
                            True,
                    },
                )

        self.stdout.write(
            self.style.SUCCESS(
                "Program types synced."
            )
        )