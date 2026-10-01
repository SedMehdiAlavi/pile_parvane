from django.db import migrations, models


OFFICIAL_SOURCE = (
    "https://calendar.ut.ac.ir/documents/2139738/7092644/Calendar-1405.pdf"
)

HOLIDAYS_1405 = [
    ("2026-03-21", "عید سعید فطر - آغاز نوروز"),
    ("2026-03-22", "تعطیل به مناسبت عید سعید فطر - عید نوروز"),
    ("2026-03-23", "عید نوروز"),
    ("2026-03-24", "عید نوروز"),
    ("2026-04-01", "روز جمهوری اسلامی ایران"),
    ("2026-04-02", "روز طبیعت"),
    ("2026-04-14", "شهادت امام جعفر صادق (ع)"),
    ("2026-05-27", "عید سعید قربان"),
    ("2026-06-04", "عید سعید غدیر خم - رحلت امام خمینی"),
    ("2026-06-05", "قیام خونین ۱۵ خرداد"),
    ("2026-06-24", "تاسوعای حسینی"),
    ("2026-06-25", "عاشورای حسینی"),
    ("2026-08-04", "اربعین حسینی"),
    ("2026-08-12", "رحلت حضرت رسول اکرم (ص) - شهادت امام حسن مجتبی (ع)"),
    ("2026-08-13", "شهادت امام رضا (ع)"),
    ("2026-08-21", "شهادت امام حسن عسکری (ع) - آغاز امامت حضرت ولیعصر (عج)"),
    ("2026-08-30", "ولادت حضرت رسول اکرم (ص) - ولادت امام جعفر صادق (ع)"),
    ("2026-11-13", "شهادت حضرت فاطمه زهرا (س)"),
    ("2026-12-23", "ولادت امام علی (ع) - روز پدر"),
    ("2027-01-06", "مبعث حضرت رسول اکرم (ص)"),
    ("2027-01-24", "ولادت حضرت قائم عجل الله تعالی فرجه"),
    ("2027-02-11", "پیروزی انقلاب اسلامی ایران"),
    ("2027-02-28", "شهادت حضرت علی (ع)"),
    ("2027-03-10", "عید سعید فطر"),
    ("2027-03-11", "تعطیل به مناسبت عید سعید فطر"),
    ("2027-03-20", "روز ملی شدن صنعت نفت ایران"),
]


def seed_1405(apps, schema_editor):
    OfficialHoliday = apps.get_model("scheduling", "OfficialHoliday")

    for gregorian_date, title in HOLIDAYS_1405:
        OfficialHoliday.objects.update_or_create(
            date=gregorian_date,
            defaults={
                "jalali_year": 1405,
                "title": title,
                "source_url": OFFICIAL_SOURCE,
            },
        )


def unseed_1405(apps, schema_editor):
    OfficialHoliday = apps.get_model("scheduling", "OfficialHoliday")
    OfficialHoliday.objects.filter(
        jalali_year=1405,
        source_url=OFFICIAL_SOURCE,
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("scheduling", "0013_instructor_unavailability_repeat_labels"),
    ]

    operations = [
        migrations.CreateModel(
            name="OfficialHoliday",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="زمان ایجاد")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="آخرین ویرایش")),
                (
                    "date",
                    models.DateField(
                        db_index=True,
                        unique=True,
                        verbose_name="تاریخ",
                    ),
                ),
                (
                    "jalali_year",
                    models.PositiveSmallIntegerField(
                        db_index=True,
                        verbose_name="سال شمسی",
                    ),
                ),
                (
                    "title",
                    models.CharField(
                        max_length=500,
                        verbose_name="عنوان تعطیلی رسمی",
                    ),
                ),
                (
                    "source_url",
                    models.URLField(
                        blank=True,
                        max_length=500,
                        verbose_name="منبع رسمی",
                    ),
                ),
            ],
            options={
                "verbose_name": "تعطیلی رسمی کشور",
                "verbose_name_plural": "تعطیلات رسمی کشور",
                "ordering": ["date"],
            },
        ),
        migrations.RunPython(seed_1405, unseed_1405),
    ]
