from django.db import migrations


def remove_service_schedule_content_type(apps, schema_editor):
    ContentType = apps.get_model("contenttypes", "ContentType")
    ContentType.objects.filter(
        app_label="operations",
        model="serviceschedule",
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("operations", "0005_remove_program_type"),
    ]

    operations = [
        migrations.DeleteModel(
            name="ServiceSchedule",
        ),
        migrations.RunPython(
            remove_service_schedule_content_type,
            migrations.RunPython.noop,
        ),
    ]
