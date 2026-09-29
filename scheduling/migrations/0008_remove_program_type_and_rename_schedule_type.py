from django.db import migrations, models


def normalize_one_time_programs(apps, schema_editor):
    Program = apps.get_model("scheduling", "Program")
    Program.objects.filter(schedule_type="one_time").update(
        repeat_mode="",
        session_count=1,
        end_date=None,
        weekdays=[],
    )


class Migration(migrations.Migration):
    dependencies = [
        ("operations", "0004_service_age_tuition_rooms_serviceschedule"),
        ("scheduling", "0007_program_notifications_reminders"),
    ]

    operations = [
        migrations.RenameField(
            model_name="program",
            old_name="program_type",
            new_name="schedule_type",
        ),
        migrations.AlterField(
            model_name="program",
            name="schedule_type",
            field=models.CharField(
                choices=[
                    ("recurring", "تکرارشونده"),
                    ("one_time", "تک‌جلسه‌ای"),
                ],
                max_length=20,
                verbose_name="نحوه برگزاری",
            ),
        ),
        migrations.RemoveField(
            model_name="program",
            name="type",
        ),
        migrations.RunPython(
            normalize_one_time_programs,
            migrations.RunPython.noop,
        ),
    ]
