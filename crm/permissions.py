from rest_framework.permissions import BasePermission


class LeadPermission(BasePermission):
    message = "اجازه مدیریت لیدها را ندارید."

    permission_map = {
        "list": "crm.view_lead",
        "retrieve": "crm.view_lead",
        "create": "crm.add_lead",
        "update": "crm.change_lead",
        "partial_update": "crm.change_lead",
        "assign": "crm.change_lead",
        "change_status": "crm.change_lead",
        "schedule_follow_up": "crm.change_lead",
    }

    def has_permission(self, request, view) -> bool:
        user = request.user

        if not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        if (
            user.organization_id is None
            or not user.organization.is_active
        ):
            return False

        permission = self.permission_map.get(view.action)

        return bool(
            permission and user.has_perm(permission)
        )

    def has_object_permission(
        self,
        request,
        view,
        lead,
    ) -> bool:
        if request.user.is_superuser:
            return True

        return (
            lead.organization_id
            == request.user.organization_id
        )