from rest_framework.permissions import (
    BasePermission,
)


class MessagePermission(BasePermission):
    permission_map = {
        "list":
            "messaging.view_message",

        "retrieve":
            "messaging.view_message",

        "create":
            "messaging.add_message",

        "mark_read":
            "messaging.view_message",

        "deliveries":
            "messaging.view_messagedelivery",
            
        "unread_count":
            "messaging.view_message",
    }

    def has_permission(
        self,
        request,
        view,
    ):
        user = request.user

        if not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        if (
            not user.organization_id
            or not user.organization.is_active
        ):
            return False

        permission = (
            self.permission_map.get(
                view.action
            )
        )

        return bool(
            permission
            and user.has_perm(
                permission
            )
        )