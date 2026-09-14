from django.contrib.auth.models import Group
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated

from messaging.serializers import (
    GroupSerializer,
)


class GroupListAPIView(ListAPIView):
    serializer_class = GroupSerializer
    permission_classes = [
        IsAuthenticated,
    ]

    queryset = Group.objects.order_by(
        "name"
    )

    def check_permissions(
        self,
        request,
    ):
        super().check_permissions(
            request
        )

        if (
            not request.user.is_superuser
            and not request.user.has_perm(
                "messaging.add_message"
            )
        ):
            self.permission_denied(
                request
            )