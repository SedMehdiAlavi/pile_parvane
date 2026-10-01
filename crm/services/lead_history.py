from crm.models import LeadAction


def record_lead_action(
    *,
    lead,
    action_type,
    actor=None,
    description="",
    result="",
    next_action="",
    follow_up=None,
    metadata=None,
):
    """Append an immutable business timeline entry for a lead."""
    return LeadAction.objects.create(
        organization=lead.organization,
        lead=lead,
        action_type=action_type,
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        description=description or "",
        result=result or "",
        next_action=next_action or lead.next_action or "",
        follow_up=follow_up,
        metadata=metadata or {},
    )


def summarize_lead_changes(before, after):
    labels = {
        "full_name": "نام",
        "mobile": "موبایل",
        "source": "منبع آشنایی",
        "subject": "خلاصه درخواست",
        "needs": "نیازها",
        "tags": "برچسب‌ها",
        "next_action": "اقدام بعدی",
        "notes": "یادداشت",
        "interested_service_id": "دسته‌بندی خدمات مورد علاقه",
    }
    changed = []
    metadata = {}
    for field, label in labels.items():
        old = before.get(field)
        new = getattr(after, field)
        if old != new:
            changed.append(label)
            metadata[field] = {"from": old, "to": new}
    return "، ".join(changed), metadata
