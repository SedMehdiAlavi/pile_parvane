from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from core.models import SecurityEvent
from core.services import security_event


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")

        if not refresh_token:
            raise ValidationError({
                "refresh": "ارسال refresh token الزامی است."
            })

        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError as exc:
            raise ValidationError({
                "refresh": "refresh token معتبر نیست."
            }) from exc

        security_event(
            event_type=(
                SecurityEvent.EventType.LOGOUT
            ),
            actor=request.user,
            target_user=request.user,
            organization=(
                request.user.organization
            ),
            identifier=(
                request.user.username
            ),
            message="خروج از API",
            metadata={
                "authentication":
                    "jwt",
            },
            request=request,
        )
        
        return Response(status=status.HTTP_204_NO_CONTENT)