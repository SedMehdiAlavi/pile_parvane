import django.core.validators
from django.db import migrations, models
from django.db.models import F, Q


def copy_service_fields_to_programs(apps, schema_editor):
    Program = apps.get_model("scheduling", "Program")
    Service = apps.get_model("operations", "Service")

    services = {
        service.id: service
        for service in Service.objects.all().iterator()
    }

    programs = []
    for program in Program.objects.all().iterator():
        service = services.get(program.service_id)
        if service is None:
            continue

        if program.capacity is None:
            program.capacity = service.capacity
        program.age_min_months = service.age_min_months
        program.age_max_months = service.age_max_months
        program.tuition = service.tuition
        programs.append(program)

    if programs:
        Program.objects.bulk_update(
            programs,
            [
                "capacity",
                "age_min_months",
                "age_max_months",
                "tuition",
            ],
            batch_size=500,
        )


class Migration(migrations.Migration):
    dependencies = [
        ("operations", "0006_remove_service_schedules"),
        ("scheduling", "0010_remove_schedule_name_fields"),
    ]

    operations = [
        migrations.AddField(
            model_name="program",
            name="age_min_months",
            field=models.PositiveIntegerField(
                default=0,
                verbose_name="حداقل سن به ماه",
            ),
        ),
        migrations.AddField(
            model_name="program",
            name="age_max_months",
            field=models.PositiveIntegerField(
                blank=True,
                null=True,
                verbose_name="حداکثر سن به ماه",
            ),
        ),
        migrations.AddField(
            model_name="program",
            name="tuition",
            field=models.DecimalField(
                decimal_places=0,
                default=0,
                max_digits=14,
                validators=[django.core.validators.MinValueValidator(0)],
                verbose_name="شهریه",
            ),
        ),
        migrations.RunPython(
            copy_service_fields_to_programs,
            migrations.RunPython.noop,
        ),
        migrations.RemoveConstraint(
            model_name="program",
            name="program_capacity_gte_1",
        ),
        migrations.AlterField(
            model_name="program",
            name="capacity",
            field=models.PositiveIntegerField(
                validators=[django.core.validators.MinValueValidator(1)],
                verbose_name="ظرفیت",
            ),
        ),
        migrations.AddConstraint(
            model_name="program",
            constraint=models.CheckConstraint(
                condition=Q(capacity__gte=1),
                name="program_capacity_gte_1",
            ),
        ),
        migrations.AddConstraint(
            model_name="program",
            constraint=models.CheckConstraint(
                condition=Q(age_min_months__gte=0),
                name="program_age_min_gte_0",
            ),
        ),
        migrations.AddConstraint(
            model_name="program",
            constraint=models.CheckConstraint(
                condition=(
                    Q(age_max_months__isnull=True)
                    | Q(age_max_months__gte=F("age_min_months"))
                ),
                name="program_age_max_gte_min",
            ),
        ),
        migrations.AddConstraint(
            model_name="program",
            constraint=models.CheckConstraint(
                condition=Q(tuition__gte=0),
                name="program_tuition_gte_0",
            ),
        ),
    ]
