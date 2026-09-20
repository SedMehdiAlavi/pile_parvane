from rest_framework.permissions import (
    BasePermission,
)


class ReportsPermission(
    BasePermission
):
    permission_required = (
        "messaging.view_reports"
    )

    def has_permission(
        self,
        request,
        view,
    ):
        user = request.user

        return bool(
            user.is_authenticated
            and (
                user.is_superuser
                or user.has_perm(
                    self.permission_required
                )
            )
        )


class SendReportsPermission(
    ReportsPermission
):
    permission_required = (
        "messaging.send_reports"
    )