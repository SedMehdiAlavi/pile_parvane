from rest_framework.permissions import BasePermission


class UserPermission(BasePermission):
    message = "اجازه انجام این عملیات را ندارید."

    permission_map = {
        "list": "accounts.view_user",
        "retrieve": "accounts.view_user",
        "create": "accounts.add_user",
        "update": "accounts.change_user",
        "partial_update": "accounts.change_user",
        "activate": "accounts.change_user",
        "deactivate": "accounts.change_user",
        "set_password": "accounts.change_user",
        "set_access": "accounts.manage_user_access",
        "access_options": "accounts.manage_user_access",
        "set_access": "accounts.manage_user_access",
    }

    def has_permission(self, request, view) -> bool:
        user = request.user

        if not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        permission = self.permission_map.get(view.action)

        return bool(
            permission and user.has_perm(permission)
        )

    def has_object_permission(
        self,
        request,
        view,
        target_user,
    ) -> bool:
        actor = request.user

        if actor.is_superuser:
            return True

        return (
            not target_user.is_superuser
            and target_user.organization_id
            == actor.organization_id
        )
        
class AccessRequestPermission(
    BasePermission
):
    message = (
        "اجازه مدیریت درخواست‌های دسترسی را ندارید."
    )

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

        if not user.organization_id:
            return False

        required_permission = getattr(
            view,
            "required_permission",
            None,
        )

        if not required_permission:
            return False

        return user.has_perm(
            required_permission
        )