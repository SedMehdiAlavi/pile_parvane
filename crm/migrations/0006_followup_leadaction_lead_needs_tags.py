import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import crm.models.lead


def migrate_legacy_lead_followups(apps, schema_editor):
    Lead = apps.get_model("crm", "Lead")
    FollowUp = apps.get_model("crm", "FollowUp")
    rows = []
    for lead in Lead.objects.exclude(next_follow_up_at__isnull=True).iterator():
        rows.append(
            FollowUp(
                organization_id=lead.organization_id,
                title=lead.next_action or f"پیگیری {lead.full_name}",
                due_at=lead.next_follow_up_at,
                assigned_to_id=lead.assigned_to_id,
                status="open",
                priority="high" if "اولویت بالا" in (lead.tags or []) else "normal",
                note=lead.notes or "",
                notify=True,
                is_primary_for_lead=True,
                lead_id=lead.id,
            )
        )
    if rows:
        FollowUp.objects.bulk_create(rows)


def reverse_legacy_lead_followups(apps, schema_editor):
    FollowUp = apps.get_model("crm", "FollowUp")
    FollowUp.objects.filter(is_primary_for_lead=True).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("crm", "0005_alter_attendance_status"),
    ]

    operations = [
        migrations.AddField(
            model_name="lead",
            name="subject",
            field=models.CharField(
                blank=True,
                max_length=250,
                verbose_name="خلاصه درخواست یا دغدغه",
            ),
        ),
        migrations.AddField(
            model_name="lead",
            name="needs",
            field=models.JSONField(
                blank=True,
                default=list,
                validators=[crm.models.lead.validate_string_list],
                verbose_name="نیازها",
            ),
        ),
        migrations.AddField(
            model_name="lead",
            name="tags",
            field=models.JSONField(
                blank=True,
                default=list,
                validators=[crm.models.lead.validate_string_list],
                verbose_name="برچسب‌ها",
            ),
        ),
        migrations.AddField(
            model_name="lead",
            name="next_action",
            field=models.CharField(
                blank=True,
                max_length=250,
                verbose_name="اقدام بعدی",
            ),
        ),
        migrations.CreateModel(
            name="FollowUp",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="زمان ایجاد")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="آخرین ویرایش")),
                ("title", models.CharField(max_length=250, verbose_name="عنوان پیگیری")),
                ("due_at", models.DateTimeField(db_index=True, verbose_name="زمان سررسید")),
                ("completed_at", models.DateTimeField(blank=True, null=True, verbose_name="زمان انجام")),
                ("status", models.CharField(choices=[("open", "باز"), ("done", "انجام‌شده"), ("cancelled", "لغوشده")], db_index=True, default="open", max_length=20, verbose_name="وضعیت")),
                ("priority", models.CharField(choices=[("normal", "عادی"), ("high", "مهم"), ("urgent", "فوری")], db_index=True, default="normal", max_length=20, verbose_name="اولویت")),
                ("note", models.TextField(blank=True, verbose_name="توضیح")),
                ("notify", models.BooleanField(default=True, verbose_name="یادآوری فعال باشد")),
                ("is_primary_for_lead", models.BooleanField(default=False, verbose_name="پیگیری اصلی لید")),
                ("assigned_to", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="assigned_follow_ups", to=settings.AUTH_USER_MODEL, verbose_name="مسئول پیگیری")),
                ("child", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="follow_ups", to="crm.child", verbose_name="کودک مرتبط")),
                ("completed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="completed_follow_ups", to=settings.AUTH_USER_MODEL, verbose_name="انجام‌دهنده")),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="created_follow_ups", to=settings.AUTH_USER_MODEL, verbose_name="ایجادکننده")),
                ("lead", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="follow_ups", to="crm.lead", verbose_name="لید مرتبط")),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="follow_ups", to="organizations.organization", verbose_name="مجموعه")),
                ("parent", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="follow_ups", to="crm.parent", verbose_name="والد مرتبط")),
                ("registration", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="follow_ups", to="crm.registration", verbose_name="ثبت‌نام مرتبط")),
            ],
            options={
                "verbose_name": "پیگیری",
                "verbose_name_plural": "پیگیری‌ها",
                "ordering": ["due_at", "id"],
                "indexes": [
                    models.Index(fields=["organization", "status", "due_at"], name="followup_org_status_due_idx"),
                    models.Index(fields=["organization", "assigned_to", "due_at"], name="followup_org_owner_due_idx"),
                    models.Index(fields=["lead", "status", "due_at"], name="followup_lead_status_due_idx"),
                ],
                "constraints": [
                    models.UniqueConstraint(condition=models.Q(is_primary_for_lead=True, status="open"), fields=("lead",), name="unique_open_primary_followup_per_lead"),
                ],
            },
        ),
        migrations.RunPython(
            migrate_legacy_lead_followups,
            reverse_legacy_lead_followups,
        ),
        migrations.CreateModel(
            name="LeadAction",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="زمان ایجاد")),
                ("updated_at", models.DateTimeField(auto_now=True, verbose_name="آخرین ویرایش")),
                ("action_type", models.CharField(choices=[("created", "ایجاد لید"), ("updated", "ویرایش لید"), ("status_changed", "تغییر وضعیت"), ("assigned", "تغییر مسئول پیگیری"), ("follow_up_created", "ایجاد پیگیری"), ("follow_up_updated", "ویرایش پیگیری"), ("follow_up_attached", "اتصال پیگیری"), ("follow_up_detached", "جداسازی پیگیری"), ("follow_up_done", "انجام پیگیری"), ("follow_up_reopened", "بازگشایی پیگیری"), ("follow_up_cancelled", "لغو پیگیری"), ("conversion", "تبدیل به ثبت‌نام"), ("note", "ثبت اقدام/یادداشت")], db_index=True, max_length=40, verbose_name="نوع اقدام")),
                ("description", models.TextField(blank=True, verbose_name="شرح اقدام")),
                ("result", models.CharField(blank=True, max_length=250, verbose_name="نتیجه")),
                ("next_action", models.CharField(blank=True, max_length=250, verbose_name="اقدام بعدی")),
                ("metadata", models.JSONField(blank=True, default=dict, verbose_name="جزئیات فنی")),
                ("actor", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="lead_actions", to=settings.AUTH_USER_MODEL, verbose_name="کاربر")),
                ("follow_up", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="lead_actions", to="crm.followup", verbose_name="پیگیری مرتبط")),
                ("lead", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="actions", to="crm.lead", verbose_name="لید")),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="lead_actions", to="organizations.organization", verbose_name="مجموعه")),
            ],
            options={
                "verbose_name": "تاریخچه اقدام لید",
                "verbose_name_plural": "تاریخچه اقدامات لید",
                "ordering": ["-created_at", "-id"],
                "indexes": [
                    models.Index(fields=["lead", "created_at"], name="leadaction_lead_created_idx"),
                    models.Index(fields=["organization", "created_at"], name="leadaction_org_created_idx"),
                ],
            },
        ),
    ]
