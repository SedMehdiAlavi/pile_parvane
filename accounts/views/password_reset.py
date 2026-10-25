from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)
from rest_framework.exceptions import (
    ValidationError,
)
from rest_framework.permissions import (
    AllowAny,
)
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import (
    PasswordResetRequest,
)
from accounts.serializers import (
    PasswordResetRequestSerializer,
    PasswordResetSetPasswordSerializer,
    PasswordResetVerifySerializer,
)
from accounts.services import (
    create_password_reset_request,
    send_password_reset_otp,
    set_new_password,
    verify_password_reset_otp,
)
from core.models import SecurityEvent
from core.services import security_event


def _detail(exc):
    if hasattr(
        exc,
        "message_dict",
    ):
        return exc.message_dict

    return {
        "detail":
            exc.messages
    }


def _client_ip(request):
    forwarded = request.META.get(
        "HTTP_X_FORWARDED_FOR"
    )

    if forwarded:
        return (
            forwarded
            .split(",")[0]
            .strip()
        )

    return request.META.get(
        "REMOTE_ADDR"
    )


class PasswordResetRequestAPIView(
    APIView
):
    permission_classes = [
        AllowAny,
    ]

    def post(
        self,
        request,
    ):
        serializer = (
            PasswordResetRequestSerializer(
                data=request.data
            )
        )

        serializer.is_valid(
            raise_exception=True
        )


        reset_request = (
            create_password_reset_request(
                email=(
                    serializer
                    .validated_data[
                        "email"
                    ]
                ),
                requested_ip=(
                    _client_ip(request)
                ),
            )
        )
        
        security_event(
            event_type=(
                SecurityEvent
                .EventType
                .PASSWORD_RESET_REQUESTED
            ),
            target_user=(
                reset_request.user
            ),
            organization=(
                reset_request.user.organization
                if reset_request.user_id
                else None
            ),
            identifier=(
                reset_request.requested_email
            ),
            message=(
                "درخواست بازیابی رمز عبور"
            ),
            request=request,
        )


        try:
            send_password_reset_otp(
                reset_request_id=(
                    reset_request.id
                )
            )

        except DjangoValidationError:
            # عمداً خطای ارسال ایمیل
            # به کاربر عمومی نمایش داده نمی‌شود.
            pass


        return Response({
            "public_id":
                reset_request.public_id,

            "message": (
                "اگر حساب فعالی با این ایمیل وجود داشته باشد، "
                "کد بازیابی ارسال شده است."
            ),
        })


class PasswordResetResendAPIView(
    APIView
):
    permission_classes = [
        AllowAny,
    ]

    def post(
        self,
        request,
        public_id,
    ):
        try:
            reset_request = (
                PasswordResetRequest.objects.get(
                    public_id=public_id
                )
            )

        except PasswordResetRequest.DoesNotExist:
            return Response({
                "message": (
                    "اگر درخواست معتبر باشد، "
                    "کد جدید ارسال شده است."
                )
            })


        try:
            send_password_reset_otp(
                reset_request_id=(
                    reset_request.id
                )
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                _detail(exc)
            ) from exc


        return Response({
            "message":
                "اگر درخواست معتبر باشد، کد جدید ارسال شده است."
        })


class PasswordResetVerifyAPIView(
    APIView
):
    permission_classes = [
        AllowAny,
    ]

    def post(
        self,
        request,
        public_id,
    ):
        serializer = (
            PasswordResetVerifySerializer(
                data=request.data
            )
        )

        serializer.is_valid(
            raise_exception=True
        )


        try:
            verify_password_reset_otp(
                public_id=public_id,
                code=(
                    serializer
                    .validated_data[
                        "code"
                    ]
                ),
            )

        except (
            PasswordResetRequest.DoesNotExist,
            DjangoValidationError,
        ) as exc:
            if isinstance(
                exc,
                PasswordResetRequest.DoesNotExist,
            ):
                raise ValidationError({
                    "code":
                        "کد تأیید نامعتبر است."
                }) from exc

            raise ValidationError(
                _detail(exc)
            ) from exc

        reset_request = (
            PasswordResetRequest.objects
            .select_related(
                "user",
                "user__organization",
            )
            .get(
                public_id=public_id
            )
        )

        security_event(
            event_type=(
                SecurityEvent
                .EventType
                .PASSWORD_RESET_VERIFIED
            ),
            target_user=(
                reset_request.user
            ),
            organization=(
                reset_request.user.organization
                if reset_request.user_id
                else None
            ),
            identifier=(
                reset_request.requested_email
            ),
            message=(
                "کد بازیابی رمز تأیید شد"
            ),
            request=request,
        )

        return Response({
            "verified":
                True,
        })


class PasswordResetSetPasswordAPIView(
    APIView
):
    permission_classes = [
        AllowAny,
    ]

    def post(
        self,
        request,
        public_id,
    ):
        serializer = (
            PasswordResetSetPasswordSerializer(
                data=request.data
            )
        )

        serializer.is_valid(
            raise_exception=True
        )


        try:
            user = set_new_password(
                public_id=public_id,
                new_password=(
                    serializer
                    .validated_data[
                        "new_password"
                    ]
                ),
            )

        except (
            PasswordResetRequest.DoesNotExist,
            DjangoValidationError,
        ) as exc:
            if isinstance(
                exc,
                PasswordResetRequest.DoesNotExist,
            ):
                raise ValidationError({
                    "detail":
                        "درخواست بازیابی معتبر نیست یا منقضی شده است."
                }) from exc

            raise ValidationError(
                _detail(exc)
            ) from exc
            
        security_event(
            event_type=(
                SecurityEvent
                .EventType
                .PASSWORD_CHANGED
            ),
            target_user=user,
            organization=user.organization,
            identifier=user.username,
            message=(
                "رمز عبور توسط فرآیند بازیابی تغییر کرد"
            ),
            metadata={
                "source":
                    "password_reset",
            },
            request=request,
        )


        return Response({
            "password_changed":
                True,
        })