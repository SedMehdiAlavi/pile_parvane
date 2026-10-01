from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("operations", "0006_remove_service_schedules"),
        ("scheduling", "0011_move_service_registration_fields_to_program"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="service",
            name="service_capacity_gte_1",
        ),
        migrations.RemoveConstraint(
            model_name="service",
            name="service_age_min_gte_0",
        ),
        migrations.RemoveConstraint(
            model_name="service",
            name="service_age_max_gte_min",
        ),
        migrations.RemoveConstraint(
            model_name="service",
            name="service_tuition_gte_0",
        ),
        migrations.RemoveField(
            model_name="service",
            name="description",
        ),
        migrations.RemoveField(
            model_name="service",
            name="capacity",
        ),
        migrations.RemoveField(
            model_name="service",
            name="age_min_months",
        ),
        migrations.RemoveField(
            model_name="service",
            name="age_max_months",
        ),
        migrations.RemoveField(
            model_name="service",
            name="tuition",
        ),
    ]
