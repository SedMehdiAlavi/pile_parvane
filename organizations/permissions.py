from rest_framework.permissions import BasePermission


class OrganizationPermission(BasePermission):
    message = "اجازه انجام این عملیات را ندارید."

    permission_map = {
        "list": "organizations.view_organization",
        "retrieve": "organizations.view_organization",
        "update": "organizations.change_organization",
        "partial_update": "organizations.change_organization",
    }

    def has_permission(self, request, view) -> bool:
        user = request.user

        if not user.is_authenticated:
            return False

        if user.is_superuser:
            return True

        permission = self.permission_map.get(view.action)

        if permission is None:
            return False

        return user.has_perm(permission)

    def has_object_permission(
        self,
        request,
        view,
        organization,
    ) -> bool:
        user = request.user

        if user.is_superuser:
            return True

        return user.organization_id == organization.id