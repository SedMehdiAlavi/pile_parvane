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
        "history": "crm.view_lead",
        "add_action": "crm.change_lead",
        "convert_to_registration":
        "crm.change_lead",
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

        if view.action == "convert_to_registration":
            return user.has_perms([
                "crm.change_lead",
                "crm.add_parent",
                "crm.add_child",
                "crm.add_registration",
            ])
                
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
        
        
class ParentPermission(BasePermission):
    permission_map = {
        "list": "crm.view_parent",
        "retrieve": "crm.view_parent",
        "create": "crm.add_parent",
        "update": "crm.change_parent",
        "partial_update": "crm.change_parent",
    }

    def has_permission(self, request, view):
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

        permission = self.permission_map.get(
            view.action
        )

        return bool(
            permission
            and user.has_perm(permission)
        )

    def has_object_permission(
        self,
        request,
        view,
        obj,
    ):
        return (
            request.user.is_superuser
            or obj.organization_id
            == request.user.organization_id
        )


class ChildPermission(ParentPermission):
    permission_map = {
        "list": "crm.view_child",
        "retrieve": "crm.view_child",
        "create": "crm.add_child",
        "update": "crm.change_child",
        "partial_update": "crm.change_child",
    }


class RegistrationPermission(
    ParentPermission
):
    permission_map = {
        "list": "crm.view_registration",
        "retrieve": "crm.view_registration",
        "create": "crm.add_registration",
        "update": "crm.change_registration",
        "partial_update":
            "crm.change_registration",
        "upload_receipt":
            "crm.change_registration",
        "confirm_payment_action":
            "crm.change_registration",

        "confirm_registration_action":
            "crm.change_registration",

        "reject_registration_action":
            "crm.change_registration",
    }
    
class AttendancePermission(
    ParentPermission
):
    permission_map = {
        "list": "crm.view_attendance",
        "retrieve": "crm.view_attendance",
        "update": "crm.change_attendance",
        "partial_update":
            "crm.change_attendance",
    }

class FollowUpPermission(ParentPermission):
    permission_map = {
        "list": "crm.view_followup",
        "retrieve": "crm.view_followup",
        "create": "crm.add_followup",
        "update": "crm.change_followup",
        "partial_update": "crm.change_followup",
        "destroy": "crm.delete_followup",
        "complete": "crm.change_followup",
        "reopen": "crm.change_followup",
    }
