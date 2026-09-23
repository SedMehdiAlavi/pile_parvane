from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):
    dependencies = [
        ("scheduling", "0006_program_repeat_mode_program_session_count_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="program",
            name="notify_schedule_changes",
            field=models.BooleanField(default=False, verbose_name="اعلان تغییر برنامه برای والدین"),
        ),
        migrations.AddField(
            model_name="program",
            name="reminder_enabled",
            field=models.BooleanField(default=False, verbose_name="یادآوری جلسه فعال باشد"),
        ),
        migrations.AddField(
            model_name="program",
            name="reminder_minutes_before",
            field=models.PositiveIntegerField(
                default=240,
                validators=[django.core.validators.MinValueValidator(15), django.core.validators.MaxValueValidator(10080)],
                verbose_name="فاصله یادآوری تا جلسه (دقیقه)",
            ),
        ),
        migrations.AddField(
            model_name="program",
            name="reminder_note",
            field=models.CharField(blank=True, default="", max_length=500, verbose_name="متن تکمیلی یادآوری"),
        ),
    ]
