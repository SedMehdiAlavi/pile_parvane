"""Access rule for the personal in-app message mailbox.

Viewing one's own mailbox is a basic feature of an active organization
account. Sending messages and inspecting delivery reports still require
explicit permissions.
"""


def can_view_messages(user):
    if not user.is_authenticated or not user.is_active:
        return False

    if user.is_superuser:
        return True

    if not user.organization_id or not user.organization.is_active:
        return False

    # Keep an administrator's explicit permission denial effective.
    return not user.denied_permissions.filter(
        content_type__app_label="messaging",
        codename="view_message",
    ).exists()
