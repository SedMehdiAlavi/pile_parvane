from django.db import migrations, models


def backfill_weekdays(apps, schema_editor):
    InstructorUnavailability = apps.get_model(
        "scheduling", "InstructorUnavailability"
    )

    for block in InstructorUnavailability.objects.filter(
        repeat_mode="weekly",
        weekday__isnull=True,
    ).only("id", "date"):
        block.weekday = block.date.weekday()
        block.save(update_fields=["weekday"])


def clear_weekdays(apps, schema_editor):
    InstructorUnavailability = apps.get_model(
        "scheduling", "InstructorUnavailability"
    )
    InstructorUnavailability.objects.update(weekday=None)


class Migration(migrations.Migration):
    dependencies = [
        ("scheduling", "0011_move_service_registration_fields_to_program"),
    ]

    operations = [
        migrations.AddField(
            model_name="instructorunavailability",
            name="weekday",
            field=models.PositiveSmallIntegerField(
                blank=True,
                choices=[
                    (5, "شنبه"),
                    (6, "یکشنبه"),
                    (0, "دوشنبه"),
                    (1, "سه‌شنبه"),
                    (2, "چهارشنبه"),
                    (3, "پنجشنبه"),
                    (4, "جمعه"),
                ],
                null=True,
                verbose_name="روز هفته",
            ),
        ),
        migrations.AlterField(
            model_name="instructorunavailability",
            name="repeat_mode",
            field=models.CharField(
                choices=[
                    ("once", "فقط همین روز"),
                    ("weekly", "هفتگی تا پایان ماه"),
                    ("weekly_year", "هفتگی تا پایان سال"),
                ],
                db_index=True,
                default="once",
                max_length=20,
                verbose_name="نوع تکرار",
            ),
        ),
        migrations.RunPython(
            backfill_weekdays,
            clear_weekdays,
        ),
    ]
