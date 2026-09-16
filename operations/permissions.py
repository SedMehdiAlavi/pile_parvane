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
        
        
class RoomPermission(BasePermission):
    message = "اجازه انجام این عملیات را ندارید."

    permission_map = {
        "list": "operations.view_room",
        "retrieve": "operations.view_room",
        "create": "operations.add_room",
        "update": "operations.change_room",
        "partial_update": "operations.change_room",
        "activate": "operations.change_room",
        "deactivate": "operations.change_room",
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
        room,
    ) -> bool:
        if request.user.is_superuser:
            return True

        return (
            room.organization_id
            == request.user.organization_id
        )
        
        
class InstructorPermission(BasePermission):
    message = "اجازه انجام این عملیات را ندارید."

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

        permission_map = {
            "list": (
                "operations.view_instructor",
            ),
            "retrieve": (
                "operations.view_instructor",
            ),
            "create": (
                "operations.add_instructor",
                "operations.add_organizationinstructor",
            ),
            "update": (
                "operations.change_instructor",
            ),
            "partial_update": (
                "operations.change_instructor",
            ),
            "activate": (
                "operations.change_instructor",
            ),
            "deactivate": (
                "operations.change_instructor",
            ),
            "activate_membership": (
                "operations.change_organizationinstructor",
            ),
            "deactivate_membership": (
                "operations.change_organizationinstructor",
            ),
        }

        permissions = permission_map.get(view.action)

        if permissions is None:
            return False

        if isinstance(permissions, str):
            permissions = (permissions,)

        return user.has_perms(permissions)

    def has_object_permission(
        self,
        request,
        view,
        instructor,
    ) -> bool:
        user = request.user

        if user.is_superuser:
            return True

        return instructor.organization_memberships.filter(
            organization_id=user.organization_id,
        ).exists()
        
        
class ProgramTypePermission(
    BasePermission
):
    permission_map = {
        "list":
            "operations.view_programtype",

        "retrieve":
            "operations.view_programtype",

        "create":
            "operations.add_programtype",

        "update":
            "operations.change_programtype",

        "partial_update":
            "operations.change_programtype",

        "destroy":
            "operations.delete_programtype",

        "reorder":
            "operations.change_programtype",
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