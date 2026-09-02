from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import UserPermission
from accounts.serializers import (
    SetPasswordSerializer,
    UserSerializer,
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
            .prefetch_related("groups")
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

        return Response(status=status.HTTP_204_NO_CONTENT)