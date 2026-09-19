from rest_framework.permissions import (
    BasePermission,
)


class CoreLogPermission(
    BasePermission
):
    message = (
        "اجازه مشاهده این لاگ‌ها را ندارید."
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

        permission = getattr(
            view,
            "permission_required",
            None,
        )

        return bool(
            permission
            and user.has_perm(
                permission
            )
        )