from core.models import (
    AuditLog,
    SecurityEvent,
)


SENSITIVE_KEYS = {
    "password",
    "password_hash",
    "new_password",
    "new_password_confirm",
    "otp",
    "otp_hash",
    "code",
    "token",
    "access",
    "refresh",
}


def client_ip(request):
    if request is None:
        return None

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


def _sanitize(value):
    if isinstance(
        value,
        dict,
    ):
        result = {}

        for key, item in value.items():
            if (
                str(key).lower()
                in SENSITIVE_KEYS
            ):
                result[key] = "***"

            else:
                result[key] = (
                    _sanitize(item)
                )

        return result


    if isinstance(
        value,
        (list, tuple),
    ):
        return [
            _sanitize(item)
            for item in value
        ]


    return value


def audit_log(
    *,
    action,
    actor=None,
    organization=None,
    obj=None,
    app_label="",
    model_name="",
    object_id="",
    object_repr="",
    message="",
    changes=None,
    metadata=None,
    request=None,
):
    if obj is not None:
        meta = obj._meta

        app_label = (
            app_label
            or meta.app_label
        )

        model_name = (
            model_name
            or meta.model_name
        )

        object_id = (
            object_id
            or str(obj.pk or "")
        )

        object_repr = (
            object_repr
            or str(obj)[:255]
        )


    if organization is None:
        if obj is not None:
            organization = getattr(
                obj,
                "organization",
                None,
            )

            if organization is None:
                program = getattr(
                    obj,
                    "program",
                    None,
                )

                if program is not None:
                    organization = (
                        program.organization
                    )

        if (
            organization is None
            and actor is not None
        ):
            organization = getattr(
                actor,
                "organization",
                None,
            )


    return AuditLog.objects.create(
        organization=organization,
        actor=actor,
        action=action,
        app_label=app_label,
        model_name=model_name,
        object_id=str(
            object_id or ""
        ),
        object_repr=(
            object_repr or ""
        )[:255],
        message=message,
        changes=_sanitize(
            changes or {}
        ),
        metadata=_sanitize(
            metadata or {}
        ),
        ip_address=client_ip(
            request
        ),
        user_agent=(
            request.META.get(
                "HTTP_USER_AGENT",
                "",
            )[:2000]
            if request
            else ""
        ),
        request_path=(
            request.path[:500]
            if request
            else ""
        ),
        request_method=(
            request.method[:10]
            if request
            else ""
        ),
    )


def security_event(
    *,
    event_type,
    severity=SecurityEvent.Severity.INFO,
    actor=None,
    target_user=None,
    organization=None,
    identifier="",
    message="",
    metadata=None,
    request=None,
):
    if (
        organization is None
        and target_user is not None
    ):
        organization = getattr(
            target_user,
            "organization",
            None,
        )

    if (
        organization is None
        and actor is not None
    ):
        organization = getattr(
            actor,
            "organization",
            None,
        )


    return SecurityEvent.objects.create(
        organization=organization,
        actor=actor,
        target_user=target_user,
        event_type=event_type,
        severity=severity,
        identifier=(
            identifier or ""
        )[:255],
        message=message,
        metadata=_sanitize(
            metadata or {}
        ),
        ip_address=client_ip(
            request
        ),
        user_agent=(
            request.META.get(
                "HTTP_USER_AGENT",
                "",
            )[:2000]
            if request
            else ""
        ),
        request_path=(
            request.path[:500]
            if request
            else ""
        ),
    )