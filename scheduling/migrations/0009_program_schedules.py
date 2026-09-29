import django.core.validators
import django.db.models.deletion
from django.db import migrations, models

import scheduling.models.program


def copy_existing_program_patterns(apps, schema_editor):
    Program = apps.get_model("scheduling", "Program")
    ProgramSchedule = apps.get_model("scheduling", "ProgramSchedule")

    rows = []
    for program in Program.objects.all().iterator():
        rows.append(
            ProgramSchedule(
                program_id=program.id,
                title=program.session_name or "",
                weekdays=list(program.weekdays or []),
                start_time=program.start_time,
                duration_minutes=program.duration_minutes,
                position=0,
            )
        )

    ProgramSchedule.objects.bulk_create(rows, batch_size=500)


class Migration(migrations.Migration):
    dependencies = [
        ("scheduling", "0008_remove_program_type_and_rename_schedule_type"),
    ]

    operations = [
        migrations.CreateModel(
            name="ProgramSchedule",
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
                (
                    "created_at",
                    models.DateTimeField(
                        auto_now_add=True,
                        verbose_name="زمان ایجاد",
                    ),
                ),
                (
                    "updated_at",
                    models.DateTimeField(
                        auto_now=True,
                        verbose_name="آخرین ویرایش",
                    ),
                ),
                (
                    "title",
                    models.CharField(
                        blank=True,
                        default="",
                        max_length=100,
                        verbose_name="نام سانس",
                    ),
                ),
                (
                    "weekdays",
                    models.JSONField(
                        default=list,
                        validators=[scheduling.models.program.validate_weekdays],
                        verbose_name="روزهای هفته",
                    ),
                ),
                (
                    "start_time",
                    models.TimeField(verbose_name="ساعت شروع"),
                ),
                (
                    "duration_minutes",
                    models.PositiveIntegerField(
                        validators=[django.core.validators.MinValueValidator(1)],
                        verbose_name="مدت به دقیقه",
                    ),
                ),
                (
                    "position",
                    models.PositiveIntegerField(
                        default=0,
                        verbose_name="ترتیب",
                    ),
                ),
                (
                    "program",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="schedules",
                        to="scheduling.program",
                        verbose_name="برنامه",
                    ),
                ),
            ],
            options={
                "verbose_name": "سانس برنامه",
                "verbose_name_plural": "سانس‌های برنامه",
                "ordering": ("position", "id"),
            },
        ),
        migrations.AddConstraint(
            model_name="programschedule",
            constraint=models.CheckConstraint(
                condition=models.Q(duration_minutes__gte=1),
                name="program_schedule_duration_gte_1",
            ),
        ),
        migrations.RunPython(
            copy_existing_program_patterns,
            migrations.RunPython.noop,
        ),
    ]
