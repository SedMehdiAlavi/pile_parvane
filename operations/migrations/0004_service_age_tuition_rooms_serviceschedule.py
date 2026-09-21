# Generated for service completion: age range, tuition, rooms and schedules.

import django.core.validators
import django.db.models.deletion
from django.db import migrations, models

import operations.models.service


class Migration(migrations.Migration):

    dependencies = [
        ("operations", "0003_programtype_service_program_type_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="service",
            name="age_max_months",
            field=models.PositiveIntegerField(
                blank=True,
                null=True,
                verbose_name="حداکثر سن به ماه",
            ),
        ),
        migrations.AddField(
            model_name="service",
            name="age_min_months",
            field=models.PositiveIntegerField(
                default=0,
                verbose_name="حداقل سن به ماه",
            ),
        ),
        migrations.AddField(
            model_name="service",
            name="rooms",
            field=models.ManyToManyField(
                blank=True,
                related_name="services",
                to="operations.room",
                verbose_name="اتاق‌های پیشنهادی",
            ),
        ),
        migrations.AddField(
            model_name="service",
            name="tuition",
            field=models.DecimalField(
                decimal_places=0,
                default=0,
                max_digits=14,
                validators=[django.core.validators.MinValueValidator(0)],
                verbose_name="شهریه",
            ),
        ),
        migrations.CreateModel(
            name="ServiceSchedule",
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
                        validators=[operations.models.service.validate_service_weekdays],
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
                        default=60,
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
                    "service",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="schedules",
                        to="operations.service",
                        verbose_name="خدمت",
                    ),
                ),
            ],
            options={
                "verbose_name": "سانس خدمت",
                "verbose_name_plural": "سانس‌های خدمت",
                "ordering": ("position", "id"),
            },
        ),
        migrations.AddConstraint(
            model_name="service",
            constraint=models.CheckConstraint(
                condition=models.Q(age_min_months__gte=0),
                name="service_age_min_gte_0",
            ),
        ),
        migrations.AddConstraint(
            model_name="service",
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(age_max_months__isnull=True)
                    | models.Q(age_max_months__gte=models.F("age_min_months"))
                ),
                name="service_age_max_gte_min",
            ),
        ),
        migrations.AddConstraint(
            model_name="service",
            constraint=models.CheckConstraint(
                condition=models.Q(tuition__gte=0),
                name="service_tuition_gte_0",
            ),
        ),
        migrations.AddConstraint(
            model_name="serviceschedule",
            constraint=models.CheckConstraint(
                condition=models.Q(duration_minutes__gte=1),
                name="service_schedule_duration_gte_1",
            ),
        ),
    ]
