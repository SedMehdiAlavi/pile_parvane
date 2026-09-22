from rest_framework.permissions import BasePermission


class ProgramPermission(BasePermission):
    message = "اجازه انجام این عملیات را ندارید."

    permission_map = {
        "list": "scheduling.view_program",
        "retrieve": "scheduling.view_program",
        "create": "scheduling.add_program",
        "update": "scheduling.change_program",
        "partial_update": "scheduling.change_program",
        "preview_sessions": "scheduling.view_program",
        "suggest_schedule": "scheduling.view_program",
        "activate": "scheduling.change_program",
        "preview_extension": "scheduling.view_program",
        "extend": "scheduling.change_program",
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
        program,
    ) -> bool:
        if request.user.is_superuser:
            return True

        return (
            program.organization_id
            == request.user.organization_id
        )
        
        
class ProgramInstructorPermission(BasePermission):
    message = "اجازه مدیریت مربیان برنامه را ندارید."

    permission_map = {
        "list": "scheduling.view_programinstructor",
        "retrieve": "scheduling.view_programinstructor",
        "create": "scheduling.add_programinstructor",
        "update": "scheduling.change_programinstructor",
        "partial_update": (
            "scheduling.change_programinstructor"
        ),
        "destroy": "scheduling.delete_programinstructor",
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
        assignment,
    ) -> bool:
        if request.user.is_superuser:
            return True

        return (
            assignment.program.organization_id
            == request.user.organization_id
        )
        
        
class SessionPermission(BasePermission):
    message = "اجازه مدیریت جلسات را ندارید."

    permission_map = {
        "list": "scheduling.view_session",
        "retrieve": "scheduling.view_session",
        "preview_reschedule": (
            "scheduling.change_session"
        ),
        "suggest_reschedule": "scheduling.change_session",
        "suggest_makeup": "scheduling.change_session",
        "reschedule": "scheduling.change_session",
        "cancel": "scheduling.change_session",
        "complete": "scheduling.change_session",
        "preview_makeup":
            "scheduling.change_session",

        "create_makeup":
            "scheduling.change_session",

        "waive_makeup":
            "scheduling.change_session",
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
        session,
    ) -> bool:
        if request.user.is_superuser:
            return True

        return (
            session.program.organization_id
            == request.user.organization_id
        )
        
        
class SessionInstructorPermission(BasePermission):
    message = "اجازه مدیریت مربیان جلسه را ندارید."

    permission_map = {
        "list": "scheduling.view_sessioninstructor",
        "retrieve": (
            "scheduling.view_sessioninstructor"
        ),
        "create": "scheduling.add_sessioninstructor",
        "update": "scheduling.change_sessioninstructor",
        "partial_update": (
            "scheduling.change_sessioninstructor"
        ),
        "destroy": "scheduling.delete_sessioninstructor",
        "replace": (
            "scheduling.change_sessioninstructor",
            "scheduling.add_sessioninstructor",
            "scheduling.delete_sessioninstructor",
        ),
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

        permissions = self.permission_map.get(
            view.action
        )

        if permissions is None:
            return False

        if isinstance(permissions, str):
            permissions = (permissions,)

        return user.has_perms(permissions)

    def has_object_permission(
        self,
        request,
        view,
        assignment,
    ) -> bool:
        if request.user.is_superuser:
            return True

        return (
            assignment.session.program.organization_id
            == request.user.organization_id
        )
        
        
class InstructorUnavailabilityPermission(
    BasePermission
):
    message = (
        "اجازه مدیریت محدودیت زمانی مربیان را ندارید."
    )

    permission_map = {
        "list":
            "scheduling.view_instructorunavailability",

        "retrieve":
            "scheduling.view_instructorunavailability",

        "create":
            "scheduling.add_instructorunavailability",

        "update":
            "scheduling.change_instructorunavailability",

        "partial_update":
            "scheduling.change_instructorunavailability",

        "destroy":
            "scheduling.delete_instructorunavailability",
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
        if request.user.is_superuser:
            return True

        return (
            obj.organization_id
            == request.user.organization_id
        )
        
class CalendarOverridePermission(
    BasePermission
):
    permission_map = {
        "list":
            "scheduling.view_calendaroverride",

        "retrieve":
            "scheduling.view_calendaroverride",

        "create":
            "scheduling.add_calendaroverride",

        "update":
            "scheduling.change_calendaroverride",

        "partial_update":
            "scheduling.change_calendaroverride",

        "destroy":
            "scheduling.delete_calendaroverride",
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


class CalendarSettingsPermission(
    BasePermission
):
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

        if request.method == "GET":
            return user.has_perm(
                "scheduling.view_calendaroverride"
            )

        return user.has_perm(
            "scheduling.change_calendaroverride"
        )
        
class DisruptionPermission(
    BasePermission
):
    message = (
        "اجازه مدیریت اختلال‌های برنامه را ندارید."
    )

    permission_map = {
        "list":
            "scheduling.view_disruption",

        "retrieve":
            "scheduling.view_disruption",

        "create":
            "scheduling.add_disruption",

        "resolve":
            "scheduling.change_disruption",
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
        if request.user.is_superuser:
            return True

        return (
            obj.organization_id
            == request.user.organization_id
        )