from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("scheduling", "0009_program_schedules"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="program",
            name="session_name",
        ),
        migrations.RemoveField(
            model_name="programschedule",
            name="title",
        ),
    ]
