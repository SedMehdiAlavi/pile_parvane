from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out,
    user_login_failed,
)
from django.dispatch import receiver

from core.models import SecurityEvent
from core.services import security_event


@receiver(user_logged_in)
def log_user_login(
    sender,
    request,
    user,
    **kwargs,
):
    security_event(
        event_type=(
            SecurityEvent.EventType.LOGIN_SUCCESS
        ),
        actor=user,
        target_user=user,
        organization=user.organization,
        identifier=user.username,
        message="ورود موفق کاربر",
        request=request,
    )


@receiver(user_logged_out)
def log_user_logout(
    sender,
    request,
    user,
    **kwargs,
):
    if not user:
        return

    security_event(
        event_type=(
            SecurityEvent.EventType.LOGOUT
        ),
        actor=user,
        target_user=user,
        organization=user.organization,
        identifier=user.username,
        message="خروج کاربر",
        request=request,
    )


@receiver(user_login_failed)
def log_failed_login(
    sender,
    credentials,
    request,
    **kwargs,
):
    identifier = (
        credentials.get("username")
        or credentials.get("email")
        or ""
    )

    security_event(
        event_type=(
            SecurityEvent.EventType.LOGIN_FAILED
        ),
        severity=(
            SecurityEvent.Severity.WARNING
        ),
        identifier=str(identifier),
        message="تلاش ناموفق برای ورود",
        metadata={
            "authentication":
                "django",
        },
        request=request,
    )