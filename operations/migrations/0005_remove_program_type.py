from django.db import migrations


def remove_program_type_content_type(apps, schema_editor):
    ContentType = apps.get_model("contenttypes", "ContentType")
    ContentType.objects.filter(
        app_label="operations",
        model="programtype",
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("contenttypes", "0002_remove_content_type_name"),
        ("operations", "0004_service_age_tuition_rooms_serviceschedule"),
        ("scheduling", "0008_remove_program_type_and_rename_schedule_type"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="service",
            name="program_type",
        ),
        migrations.DeleteModel(
            name="ProgramType",
        ),
        migrations.RunPython(
            remove_program_type_content_type,
            migrations.RunPython.noop,
        ),
    ]
