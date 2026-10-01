from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("scheduling", "0012_instructor_unavailability_weekday_year"),
    ]

    operations = [
        migrations.AlterField(
            model_name="instructorunavailability",
            name="repeat_mode",
            field=models.CharField(
                choices=[
                    ("once", "فقط در یک روز / ساعت مشخص"),
                    ("weekly", "تا پایان ماه"),
                    ("weekly_year", "تا پایان سال"),
                ],
                db_index=True,
                default="once",
                max_length=20,
                verbose_name="نوع محدودیت",
            ),
        ),
    ]
