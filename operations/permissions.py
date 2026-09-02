from rest_framework.permissions import BasePermission


class ServicePermission(BasePermission):
    message = "اجازه انجام این عملیات را ندارید."

    permission_map = {
        "list": "operations.view_service",
        "retrieve": "operations.view_service",
        "create": "operations.add_service",
        "update": "operations.change_service",
        "partial_update": "operations.change_service",
        "activate": "operations.change_service",
        "deactivate": "operations.change_service",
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
        service,
    ) -> bool:
        user = request.user

        if user.is_superuser:
            return True

        return (
            service.organization_id
            == user.organization_id
        )