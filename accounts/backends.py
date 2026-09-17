from django.contrib.auth.backends import (
    ModelBackend,
)


class DenyAwareModelBackend(
    ModelBackend
):
    def _get_denied_permissions(
        self,
        user_obj,
    ):
        if (
            not user_obj.is_authenticated
            or not user_obj.is_active
            or user_obj.is_superuser
        ):
            return set()


        cache = getattr(
            user_obj,
            "_denied_permission_cache",
            None,
        )


        if cache is not None:
            return cache


        denied = {
            f"{app_label}.{codename}"
            for app_label, codename
            in (
                user_obj
                .denied_permissions
                .values_list(
                    "content_type__app_label",
                    "codename",
                )
            )
        }


        user_obj._denied_permission_cache = (
            denied
        )


        return denied


    def get_all_permissions(
        self,
        user_obj,
        obj=None,
    ):
        permissions = set(
            super().get_all_permissions(
                user_obj,
                obj=obj,
            )
        )


        if (
            not user_obj.is_authenticated
            or not user_obj.is_active
        ):
            return set()


        if user_obj.is_superuser:
            return permissions


        denied = (
            self._get_denied_permissions(
                user_obj
            )
        )


        return (
            permissions
            - denied
        )


    def has_perm(
        self,
        user_obj,
        perm,
        obj=None,
    ):
        if (
            not user_obj.is_authenticated
            or not user_obj.is_active
        ):
            return False


        if user_obj.is_superuser:
            return True


        return (
            perm
            in self.get_all_permissions(
                user_obj,
                obj=obj,
            )
        )