from django.db import transaction

from crm.models import (
    Child,
    Lead,
    Parent,
    Registration,
)


@transaction.atomic
def convert_lead_to_registration(
    *,
    lead_id,
    actor,
    data,
):
    lead = (
        Lead.objects
        .select_for_update()
        .select_related(
            "organization",
            "interested_service",
        )
        .get(pk=lead_id)
    )

    service = data["service"]
    program = data.get("program")


    parent, created = Parent.objects.get_or_create(
        organization=lead.organization,
        phone=lead.mobile,
        defaults={
            "name": data["parent_name"],
            "phone2": data.get("phone2", ""),
            "city": data.get("city", ""),
            "contact_methods":
                data.get("contact_methods", []),
            "preferred_contact":
                data.get(
                    "preferred_contact",
                    "",
                ),
            "messenger_id":
                data.get("messenger_id", ""),
        },
    )

    if not created:
        parent.name = data["parent_name"]

        if "phone2" in data:
            parent.phone2 = data["phone2"]

        if "city" in data:
            parent.city = data["city"]

        if "contact_methods" in data:
            parent.contact_methods = (
                data["contact_methods"]
            )

        if "preferred_contact" in data:
            parent.preferred_contact = (
                data["preferred_contact"]
            )

        if "messenger_id" in data:
            parent.messenger_id = (
                data["messenger_id"]
            )

    parent.full_clean()
    parent.save()


    child, child_created = (
        Child.objects.get_or_create(
            organization=lead.organization,
            parent=parent,
            name=data["child_name"],
            birth_date=data[
                "child_birth_date"
            ],
            defaults={
                "gender":
                    data.get(
                        "child_gender",
                        "",
                    ),
                "concern":
                    data.get(
                        "child_concern",
                        "",
                    ),
            },
        )
    )

    if not child_created:
        if "child_gender" in data:
            child.gender = (
                data["child_gender"]
            )

        if "child_concern" in data:
            child.concern = (
                data["child_concern"]
            )

        child.full_clean()
        child.save()


    duplicate = (
        Registration.objects
        .filter(
            lead=lead,
            child=child,
            service=service,
            program=program,
        )
        .exclude(
            status__in=[
                Registration.Status.REJECTED,
                Registration.Status.CANCELLED,
            ]
        )
        .first()
    )

    if duplicate is not None:
        return duplicate, False


    registration = Registration(
        organization=lead.organization,
        lead=lead,
        parent=parent,
        child=child,
        service=service,
        program=program,
        created_by=actor,
        amount=data.get("amount"),
        payment_date=data.get(
            "payment_date"
        ),
        note=data.get("note", ""),
    )

    registration.full_clean()
    registration.save()


    lead.parent = parent
    lead.child = child
    lead.interested_service = service
    lead.status = Lead.Status.CONVERTED
    lead.next_follow_up_at = None

    lead.full_clean()

    lead.save(
        update_fields=[
            "parent",
            "child",
            "interested_service",
            "status",
            "next_follow_up_at",
            "updated_at",
        ]
    )

    return registration, True