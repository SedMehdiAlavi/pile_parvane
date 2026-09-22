from django.db import transaction

from crm.models import (
    Child,
    Lead,
    LeadAction,
    Parent,
    Registration,
)
from crm.services.lead_history import record_lead_action


@transaction.atomic
def submit_public_registration(
    *,
    organization,
    data,
):
    operation_id = data["operation_id"]


    existing = (
        Registration.objects
        .filter(
            public_operation_id=operation_id
        )
        .first()
    )

    if existing:
        return existing, False


    phone = data["phone"]


    parent, created = (
        Parent.objects.get_or_create(
            organization=organization,
            phone=phone,
            defaults={
                "name":
                    data["parent_name"],

                "phone2":
                    data.get("phone2", ""),

                "city":
                    data.get("city", ""),

                "contact_methods":
                    data.get(
                        "contact_methods",
                        [],
                    ),

                "preferred_contact":
                    data.get(
                        "preferred_contact",
                        "",
                    ),

                "messenger_id":
                    data.get(
                        "messenger_id",
                        "",
                    ),
            },
        )
    )


    if not created:
        parent.name = data["parent_name"]
        parent.phone2 = data.get(
            "phone2",
            parent.phone2,
        )
        parent.city = data.get(
            "city",
            parent.city,
        )
        parent.contact_methods = data.get(
            "contact_methods",
            parent.contact_methods,
        )
        parent.preferred_contact = data.get(
            "preferred_contact",
            parent.preferred_contact,
        )
        parent.messenger_id = data.get(
            "messenger_id",
            parent.messenger_id,
        )

    parent.full_clean()
    parent.save()


    child = (
        Child.objects
        .filter(
            organization=organization,
            parent=parent,
            name=data["child_name"],
            birth_date=data["birth_date"],
        )
        .first()
    )


    if child is None:
        child = Child(
            organization=organization,
            parent=parent,
            name=data["child_name"],
            birth_date=data["birth_date"],
            gender=data.get(
                "gender",
                "",
            ),
            concern=data.get(
                "concern",
                "",
            ),
        )

    else:
        child.gender = data.get(
            "gender",
            child.gender,
        )

        child.concern = data.get(
            "concern",
            child.concern,
        )


    child.full_clean()
    child.save()


    lead = (
        Lead.objects
        .filter(
            organization=organization,
            mobile=phone,
        )
        .first()
    )


    lead_created = lead is None

    if lead_created:
        lead = Lead(
            organization=organization,
            full_name=data["parent_name"],
            mobile=phone,
            source=data.get(
                "source",
                Lead.Source.WEBSITE,
            ),
        )


    lead.full_name = data["parent_name"]

    lead.interested_service = (
        data["service"]
    )

    lead.parent = parent
    lead.child = child

    lead.status = (
        Lead.Status.FORM_SUBMITTED
    )

    lead.notes = data.get(
        "concern",
        "",
    )
    lead.subject = data.get(
        "concern",
        lead.subject,
    )

    lead.full_clean()
    lead.save()

    record_lead_action(
        lead=lead,
        action_type=(
            LeadAction.Type.CREATED
            if lead_created
            else LeadAction.Type.UPDATED
        ),
        description=(
            "لید از فرم عمومی ایجاد شد."
            if lead_created
            else "اطلاعات لید از فرم عمومی به‌روزرسانی شد."
        ),
        result=lead.get_status_display(),
    )


    receipt = data.get("receipt")


    registration = Registration(
        organization=organization,
        lead=lead,
        parent=parent,
        child=child,
        service=data["service"],
        public_operation_id=operation_id,
        amount=data.get("amount"),
        payment_date=data.get(
            "payment_date"
        ),
        note=data.get(
            "concern",
            "",
        ),
    )


    if receipt:
        registration.receipt = receipt

        registration.payment_status = (
            Registration.PaymentStatus
            .RECEIPT_RECEIVED
        )


    registration.full_clean()
    registration.save()


    return registration, True