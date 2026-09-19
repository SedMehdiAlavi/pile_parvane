from rest_framework import status
from rest_framework.response import Response
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
)

from core.models import SecurityEvent
from core.services import security_event


class LoggedTokenObtainPairView(
    TokenObtainPairView
):
    def post(
        self,
        request,
        *args,
        **kwargs,
    ):
        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        user = serializer.user

        security_event(
            event_type=(
                SecurityEvent
                .EventType
                .LOGIN_SUCCESS
            ),
            actor=user,
            target_user=user,
            organization=(
                user.organization
            ),
            identifier=(
                user.username
            ),
            message=(
                "ورود موفق از طریق API"
            ),
            metadata={
                "authentication":
                    "jwt",
            },
            request=request,
        )

        return Response(
            serializer.validated_data,
            status=status.HTTP_200_OK,
        )