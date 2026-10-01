from django.db import migrations, models

import scheduling.models.program


class Migration(migrations.Migration):

    dependencies = [
        ("scheduling", "0014_officialholiday"),
    ]

    operations = [
        migrations.AlterField(
            model_name="program",
            name="weekdays",
            field=models.JSONField(
                blank=True,
                default=list,
                validators=[scheduling.models.program.validate_weekdays],
                verbose_name="روزهای هفته",
            ),
        ),
        migrations.AlterField(
            model_name="programschedule",
            name="weekdays",
            field=models.JSONField(
                blank=True,
                default=list,
                validators=[scheduling.models.program.validate_weekdays],
                verbose_name="روزهای هفته",
            ),
        ),
    ]
