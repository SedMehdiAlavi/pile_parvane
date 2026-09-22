from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from crm.services.followups import complete_open_lead_followups
from crm.services.lead_history import record_lead_action
from crm.models import LeadAction
from crm.models import (
    Attendance,
    Child,
    Lead,
    Payment,
    Registration,
)
from scheduling.models import Program, Session
from scheduling.services.conflicts import find_child_registration_conflicts


@transaction.atomic
def confirm_payment(
    *,
    registration_id,
    actor,
    amount,
    payment_date,
    method,
    note="",
):
    registration = (
        Registration.objects
        .select_for_update()
        .select_related(
            "organization",
        )
        .get(pk=registration_id)
    )

    if registration.status in {
        Registration.Status.REJECTED,
        Registration.Status.CANCELLED,
    }:
        raise ValidationError(
            "ثبت‌نام رد یا لغوشده قابل پرداخت نیست."
        )

    if (
        registration.payment_status
        == Registration.PaymentStatus.CONFIRMED
    ):
        payment = (
            registration.payments
            .filter(
                status=Payment.Status.CONFIRMED
            )
            .order_by("-created_at")
            .first()
        )

        return payment, False


    payment = Payment(
        registration=registration,
        amount=amount,
        date=payment_date,
        method=method,
        status=Payment.Status.CONFIRMED,
        note=note,
        created_by=actor,
    )

    if registration.receipt:
        payment.receipt.name = (
            registration.receipt.name
        )

    payment.full_clean()
    payment.save()


    registration.amount = amount
    registration.payment_date = payment_date

    registration.payment_status = (
        Registration.PaymentStatus.CONFIRMED
    )

    registration.save(
        update_fields=[
            "amount",
            "payment_date",
            "payment_status",
            "updated_at",
        ]
    )

    return payment, True


@transaction.atomic
def confirm_registration(
    *,
    registration_id,
    program,
    actor,
):
    registration = (
        Registration.objects
        .select_for_update()
        .select_related(
            "organization",
            "service",
            "child",
            "lead",
        )
        .get(pk=registration_id)
    )


    if (
        registration.status
        == Registration.Status.CONFIRMED
    ):
        return registration, False


    # Serialize confirmations for the same child so two concurrent requests
    # cannot both pass the overlap check.
    Child.objects.select_for_update().get(pk=registration.child_id)


    if registration.status in {
        Registration.Status.REJECTED,
        Registration.Status.CANCELLED,
    }:
        raise ValidationError(
            "ثبت‌نام رد یا لغوشده قابل قطعی‌شدن نیست."
        )


    if (
        registration.payment_status
        != Registration.PaymentStatus.CONFIRMED
    ):
        raise ValidationError(
            "ابتدا پرداخت باید توسط حسابداری تأیید شود."
        )


    program = (
        Program.objects
        .select_for_update()
        .select_related(
            "organization",
            "service",
        )
        .get(pk=program.pk)
    )


    if (
        program.organization_id
        != registration.organization_id
    ):
        raise ValidationError(
            "برنامه متعلق به مجموعه ثبت‌نام نیست."
        )


    if (
        program.service_id
        != registration.service_id
    ):
        raise ValidationError(
            "برنامه مربوط به خدمت ثبت‌نام نیست."
        )


    if program.status != Program.Status.ACTIVE:
        raise ValidationError(
            "فقط برنامه فعال قابل انتخاب است."
        )


    confirmed_count = (
        Registration.objects
        .filter(
            program=program,
            status=Registration.Status.CONFIRMED,
        )
        .exclude(pk=registration.pk)
        .count()
    )


    if confirmed_count >= program.effective_capacity:
        raise ValidationError(
            "ظرفیت این برنامه تکمیل شده است."
        )


    sessions = list(
        Session.objects
        .filter(program=program)
        .exclude(
            status=Session.Status.CANCELLED
        )
        .order_by("starts_at")
    )


    if not sessions:
        raise ValidationError(
            "برای این برنامه جلسه‌ای ساخته نشده است."
        )


    child_conflicts = find_child_registration_conflicts(
        child_id=registration.child_id,
        program=program,
        exclude_registration_id=registration.id,
    )

    if child_conflicts:
        raise ValidationError({
            "program": (
                "این کودک در یکی از زمان‌های این برنامه، "
                "ثبت‌نام قطعیِ هم‌زمان دیگری دارد."
            ),
        })


    registration.program = program
    registration.status = (
        Registration.Status.CONFIRMED
    )

    registration.confirmed_at = timezone.now()

    registration.full_clean()

    registration.save(
        update_fields=[
            "program",
            "status",
            "confirmed_at",
            "updated_at",
        ]
    )


    attendance_rows = []

    for session in sessions:
        attendance_rows.append(
            Attendance(
                registration=registration,
                child=registration.child,
                program=program,
                session=session,
                status=Attendance.Status.UNMARKED,
            )
        )


    Attendance.objects.bulk_create(
        attendance_rows,
        ignore_conflicts=True,
    )


    if registration.lead_id:
        lead = (
            Lead.objects
            .select_for_update()
            .get(pk=registration.lead_id)
        )

        lead.status = Lead.Status.CONVERTED
        lead.save(
            update_fields=[
                "status",
                "updated_at",
            ]
        )
        complete_open_lead_followups(
            lead=lead,
            actor=actor,
            reason="پیگیری به دلیل قطعی‌شدن ثبت‌نام بسته شد.",
        )
        record_lead_action(
            lead=lead,
            action_type=LeadAction.Type.STATUS_CHANGED,
            actor=actor,
            description="وضعیت لید پس از قطعی‌شدن ثبت‌نام به تبدیل‌شده تغییر کرد.",
            result=lead.get_status_display(),
        )


    return registration, True


@transaction.atomic
def reject_registration(
    *,
    registration_id,
    reason,
):
    registration = (
        Registration.objects
        .select_for_update()
        .get(pk=registration_id)
    )


    if (
        registration.status
        == Registration.Status.CONFIRMED
    ):
        raise ValidationError(
            "ثبت‌نام قطعی را نمی‌توان رد کرد."
        )


    registration.status = (
        Registration.Status.REJECTED
    )


    reason = reason.strip()

    if registration.note:
        registration.note = (
            f"{registration.note}\n\n"
            f"دلیل رد: {reason}"
        )
    else:
        registration.note = (
            f"دلیل رد: {reason}"
        )


    registration.save(
        update_fields=[
            "status",
            "note",
            "updated_at",
        ]
    )


    return registration