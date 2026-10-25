from django.contrib.auth.models import (
    Group,
    Permission,
)
from django.db import transaction
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import (
    PermissionDenied,
    ValidationError,
)

from accounts.models import User
from accounts.permissions import UserPermission
from accounts.serializers import (
    SetPasswordSerializer,
    UserSerializer,
    UserAccessSerializer,
    MANAGEABLE_APPS,
    ROLE_NAMES,
)

from core.models import (
    AuditLog,
    SecurityEvent,
)
from core.services import (
    audit_log,
    security_event,
)

class UserViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = UserSerializer
    permission_classes = [
        IsAuthenticated,
        UserPermission,
    ]

    def get_queryset(self):
        actor = self.request.user

        queryset = (
            User.objects
            .select_related("organization")
            .prefetch_related(
                "groups",
                "user_permissions",
                "denied_permissions",
            )
            .order_by("id")
        )

        if actor.is_superuser:
            return queryset

        if actor.organization_id is None:
            return queryset.none()

        return queryset.filter(
            organization_id=actor.organization_id,
            is_superuser=False,
        )

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        user = self.get_object()

        if not user.is_active:
            user.is_active = True
            user.save(
                update_fields=["is_active", "updated_at"],
            )

        security_event(
            event_type=(
                SecurityEvent
                .EventType
                .ACCOUNT_ACTIVATED
            ),
            actor=request.user,
            target_user=user,
            organization=user.organization,
            identifier=user.username,
            message="حساب کاربری فعال شد",
            request=request,
        )

        audit_log(
            action=AuditLog.Action.ACTIVATE,
            actor=request.user,
            organization=user.organization,
            obj=user,
            message="فعال‌سازی حساب کاربری",
            changes={
                "is_active": {
                    "from": False,
                    "to": True,
                }
            },
            request=request,
        )


        return Response(
            UserSerializer(user).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        user = self.get_object()

        if user.pk == request.user.pk:
            return Response(
                {
                    "detail": (
                        "نمی‌توانید حساب کاربری خودتان را غیرفعال کنید."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if user.is_active:
            user.is_active = False
            user.save(
                update_fields=["is_active", "updated_at"],
            )

        security_event(
            event_type=(
                SecurityEvent
                .EventType
                .ACCOUNT_DEACTIVATED
            ),
            severity=(
                SecurityEvent.Severity.WARNING
            ),
            actor=request.user,
            target_user=user,
            organization=user.organization,
            identifier=user.username,
            message="حساب کاربری غیرفعال شد",
            request=request,
        )

        audit_log(
            action=AuditLog.Action.DEACTIVATE,
            actor=request.user,
            organization=user.organization,
            obj=user,
            message="غیرفعال‌سازی حساب کاربری",
            changes={
                "is_active": {
                    "from": True,
                    "to": False,
                }
            },
            request=request,
        )

        return Response(
            UserSerializer(user).data,
            status=status.HTTP_200_OK,
        )

    @action(
        detail=True,
        methods=["post"],
        url_path="set-password",
    )
    def set_password(self, request, pk=None):
        user = self.get_object()

        serializer = SetPasswordSerializer(
            data=request.data,
            context={"target_user": user},
        )
        serializer.is_valid(raise_exception=True)

        user.set_password(
            serializer.validated_data["new_password"]
        )
        user.save(
            update_fields=["password", "updated_at"],
        )
        
        security_event(
            event_type=(
                SecurityEvent
                .EventType
                .PASSWORD_CHANGED
            ),
            severity=(
                SecurityEvent.Severity.WARNING
            ),
            actor=request.user,
            target_user=user,
            organization=user.organization,
            identifier=user.username,
            message=(
                "رمز عبور توسط مدیر تغییر کرد"
            ),
            metadata={
                "source":
                    "admin",
            },
            request=request,
        )

        audit_log(
            action=AuditLog.Action.UPDATE,
            actor=request.user,
            organization=user.organization,
            obj=user,
            message=(
                "تغییر رمز عبور توسط مدیر"
            ),
            changes={
                "password": {
                    "changed": True,
                }
            },
            request=request,
        )

        return Response(status=status.HTTP_204_NO_CONTENT)
    
    @action(
        detail=False,
        methods=["get"],
        url_path="access-options",
    )
    def access_options(
        self,
        request,
    ):
        actor = request.user


        groups = (
            Group.objects
            .filter(
                name__in=ROLE_NAMES
            )
            .prefetch_related(
                "permissions__content_type"
            )
            .order_by("name")
        )


        role_labels = {
            "organization_admin": (
                "مدیر مجموعه",
                "مدیریت کاربران، دسته‌بندی‌ها، خدمات، مربیان، تقویم و امور مجموعه.",
            ),
            "scheduler": (
                "برنامه‌ریز",
                "ایجاد و زمان‌بندی خدمات، مدیریت جلسات و تقویم و تخصیص مربیان.",
            ),
            "crm_operator": (
                "مسئول پذیرش و ثبت‌نام",
                "مدیریت خانواده‌ها، کودکان، پیگیری‌ها، ثبت‌نام‌ها و پرداخت‌ها.",
            ),
            "viewer": (
                "مشاهده‌گر",
                "مشاهده اطلاعات و گزارش‌ها بدون امکان تغییر آن‌ها.",
            ),
        }


        roles = []

        for group in sorted(
            groups,
            key=lambda group: list(role_labels).index(group.name),
        ):
            permissions = sorted(
                f"{permission.content_type.app_label}."
                f"{permission.codename}"
                for permission
                in group.permissions.all()
            )

            roles.append({
                "name":
                    group.name,

                "label": role_labels[group.name][0],

                "description": role_labels[group.name][1],

                "permissions":
                    permissions,
            })


        permissions_queryset = (
            Permission.objects
            .select_related(
                "content_type"
            )
            .filter(
                content_type__app_label__in=(
                    MANAGEABLE_APPS
                )
            )
            .order_by(
                "content_type__app_label",
                "content_type__model",
                "codename",
            )
        )


        actor_permissions = (
            set()
            if actor.is_superuser
            else set(
                actor.get_all_permissions()
            )
        )


        permissions = []

        for permission in (
            permissions_queryset
        ):
            name = (
                f"{permission.content_type.app_label}."
                f"{permission.codename}"
            )

            permissions.append({
                "name":
                    name,

                "label":
                    permission.name,

                "app_label":
                    permission.content_type.app_label,

                "model":
                    permission.content_type.model,

                "codename":
                    permission.codename,

                "can_grant": (
                    actor.is_superuser
                    or name
                    in actor_permissions
                ),
            })


        return Response({
            "roles":
                roles,

            "permissions":
                permissions,
        })
        
        
    @action(
        detail=True,
        methods=["post"],
        url_path="set-access",
    )
    @transaction.atomic
    def set_access(
        self,
        request,
        pk=None,
    ):
        target = (
            self.get_object()
        )


        if (
            target.is_superuser
        ):
            raise ValidationError({
                "detail":
                    "دسترسی Superuser از این بخش قابل تغییر نیست."
            })


        if (
            not request.user.is_superuser
            and target.pk
            == request.user.pk
        ):
            raise ValidationError({
                "detail":
                    "نمی‌توانید دسترسی حساب خودتان را از این بخش تغییر دهید."
            })


        serializer = (
            UserAccessSerializer(
                data=request.data,
                context={
                    "request":
                        request,
                },
            )
        )

        serializer.is_valid(
            raise_exception=True
        )


        data = (
            serializer.validated_data
        )


        roles = (
            data["roles"]
        )

        allowed_names = set(
            data[
                "allowed_permissions"
            ]
        )

        denied_names = set(
            data[
                "denied_permissions"
            ]
        )


        groups = list(
            Group.objects.filter(
                name__in=roles
            )
        )


        if (
            len(groups)
            != len(roles)
        ):
            raise ValidationError({
                "roles":
                    "یکی از Roleها در سیستم وجود ندارد. sync_roles را اجرا کنید."
            })


        all_permissions = (
            Permission.objects
            .select_related(
                "content_type"
            )
            .filter(
                content_type__app_label__in=(
                    MANAGEABLE_APPS
                )
            )
        )


        permission_map = {
            (
                f"{permission.content_type.app_label}."
                f"{permission.codename}"
            ): permission
            for permission
            in all_permissions
        }


        allowed_objects = [
            permission_map[name]
            for name in allowed_names
        ]

        denied_objects = [
            permission_map[name]
            for name in denied_names
        ]

        before_roles = sorted(
            target.groups.values_list(
                "name",
                flat=True,
            )
        )

        before_allowed = sorted(
            f"{app_label}.{codename}"
            for app_label, codename
            in target.user_permissions.values_list(
                "content_type__app_label",
                "codename",
            )
        )

        before_denied = sorted(
            f"{app_label}.{codename}"
            for app_label, codename
            in target.denied_permissions.values_list(
                "content_type__app_label",
                "codename",
            )
        )

        target.groups.set(
            groups
        )

        target.user_permissions.set(
            allowed_objects
        )

        target.denied_permissions.set(
            denied_objects
        )


        for cache_name in (
            "_perm_cache",
            "_user_perm_cache",
            "_group_perm_cache",
            "_denied_permission_cache",
        ):
            if hasattr(
                target,
                cache_name,
            ):
                delattr(
                    target,
                    cache_name,
                )


        target.refresh_from_db()
        
        after_roles = sorted(
            target.groups.values_list(
                "name",
                flat=True,
            )
        )

        after_allowed = sorted(
            allowed_names
        )

        after_denied = sorted(
            denied_names
        )


        security_event(
            event_type=(
                SecurityEvent
                .EventType
                .PERMISSION_CHANGED
            ),
            severity=(
                SecurityEvent.Severity.WARNING
            ),
            actor=request.user,
            target_user=target,
            organization=target.organization,
            identifier=target.username,
            message=(
                "Role یا Permission کاربر تغییر کرد"
            ),
            request=request,
        )


        audit_log(
            action=AuditLog.Action.UPDATE,
            actor=request.user,
            organization=target.organization,
            obj=target,
            message=(
                "تغییر Role و Permission کاربر"
            ),
            changes={
                "roles": {
                    "from":
                        before_roles,

                    "to":
                        after_roles,
                },

                "allowed_permissions": {
                    "from":
                        before_allowed,

                    "to":
                        after_allowed,
                },

                "denied_permissions": {
                    "from":
                        before_denied,

                    "to":
                        after_denied,
                },
            },
            request=request,
        )


        return Response(
            UserSerializer(
                target,
                context=(
                    self
                    .get_serializer_context()
                ),
            ).data,
            status=(
                status.HTTP_200_OK
            ),
        )