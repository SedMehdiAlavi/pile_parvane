from django.db import migrations, models
from django.core.validators import RegexValidator
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("operations", "0007_remove_service_registration_fields"),
        ("accounts", "0006_alter_user_options_user_denied_permissions"),
    ]

    operations = [
        migrations.AddField(
            model_name="instructor", name="user",
            field=models.OneToOneField(
                to="accounts.user", on_delete=django.db.models.deletion.SET_NULL,
                null=True, blank=True, related_name="instructor_profile",
                verbose_name="کاربر سایت",
            ),
        ),
        migrations.AddField(
            model_name="instructor", name="external_organization",
            field=models.ForeignKey(
                to="organizations.organization", on_delete=django.db.models.deletion.PROTECT,
                null=True, blank=True, related_name="external_instructors",
                verbose_name="مجموعه استفاده‌کننده از مربی خارجی",
            ),
        ),
        migrations.AlterField(
            model_name="instructor", name="mobile",
            field=models.CharField(
                max_length=11, unique=True, blank=True, null=True,
                verbose_name="شماره موبایل",
                validators=[RegexValidator(
                    regex=r"^09[0-9]{9}$", message="شماره موبایل باید ۱۱ رقم و با 09 شروع شود."
                )],
            ),
        ),
    ]
