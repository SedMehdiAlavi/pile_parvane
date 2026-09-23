from django.db import migrations, models
import django.db.models.deletion


def disable_invalid_free_person_schedules(apps, schema_editor):
    ReportSchedule = apps.get_model("messaging", "ReportSchedule")
    ReportSchedule.objects.filter(
        report_type="free_person",
        instructor__isnull=True,
    ).update(is_active=False, next_run_at=None)


class Migration(migrations.Migration):
    dependencies = [
        ("messaging", "0003_reportschedule_reportdelivery"),
        ("operations", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="reportschedule",
            name="instructor",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="report_schedules",
                to="operations.instructor",
                verbose_name="مربی گزارش",
            ),
        ),
        migrations.AddField(
            model_name="reportschedule",
            name="next_run_at",
            field=models.DateTimeField(
                blank=True, db_index=True, null=True, verbose_name="اجرای بعدی"
            ),
        ),
        migrations.AddField(
            model_name="reportschedule",
            name="last_sent_at",
            field=models.DateTimeField(
                blank=True, null=True, verbose_name="آخرین ارسال"
            ),
        ),
        migrations.RunPython(
            disable_invalid_free_person_schedules,
            migrations.RunPython.noop,
        ),
        migrations.AddField(
            model_name="reportdelivery",
            name="scheduled_for",
            field=models.DateTimeField(
                blank=True, db_index=True, null=True, verbose_name="نوبت زمان‌بندی‌شده"
            ),
        ),
        migrations.AlterField(
            model_name="reportdelivery",
            name="status",
            field=models.CharField(
                choices=[("pending", "در حال ارسال"), ("success", "موفق"), ("failed", "ناموفق")],
                db_index=True,
                max_length=20,
                verbose_name="وضعیت",
            ),
        ),
        migrations.AddConstraint(
            model_name="reportdelivery",
            constraint=models.UniqueConstraint(
                condition=models.Q(
                    schedule__isnull=False,
                    scheduled_for__isnull=False,
                ),
                fields=("schedule", "scheduled_for"),
                name="unique_scheduled_report_delivery",
            ),
        ),
    ]
