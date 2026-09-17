import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import (
    check_password,
    make_password,
)
from django.contrib.auth.password_validation import (
    validate_password,
)
from django.core.exceptions import (
    ValidationError,
)
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from accounts.models import (
    PasswordResetRequest,
    User,
)


def _generate_otp():
    return (
        f"{secrets.randbelow(1_000_000):06d}"
    )


def _normalize_email(email):
    return (
        User.objects.normalize_email(
            email.strip()
        )
    )


def _find_user(email):
    return (
        User.objects
        .filter(
            email__iexact=email,
            is_active=True,
        )
        .order_by("id")
        .first()
    )


def _generic_reset_error():
    return ValidationError({
        "detail":
            "درخواست بازیابی معتبر نیست یا منقضی شده است."
    })


@transaction.atomic
def create_password_reset_request(
    *,
    email,
    requested_ip=None,
):
    email = _normalize_email(
        email
    )

    user = _find_user(
        email
    )


    if user:
        PasswordResetRequest.objects.filter(
            user=user,
            status__in=[
                PasswordResetRequest.Status.PENDING,
                PasswordResetRequest.Status.VERIFIED,
            ],
        ).update(
            status=(
                PasswordResetRequest
                .Status
                .INVALIDATED
            ),
            updated_at=timezone.now(),
        )


    otp = _generate_otp()


    reset_request = (
        PasswordResetRequest.objects.create(
            requested_email=email,
            user=user,
            requested_ip=requested_ip,
            status=(
                PasswordResetRequest
                .Status
                .PENDING
            ),
            otp_hash=(
                make_password(
                    otp
                )
            ),
        )
    )


    return reset_request


def send_password_reset_otp(
    *,
    reset_request_id,
):
    with transaction.atomic():
        reset_request = (
            PasswordResetRequest.objects
            .select_for_update()
            .select_related(
                "user"
            )
            .get(
                pk=reset_request_id
            )
        )


        if (
            reset_request.status
            != PasswordResetRequest.Status.PENDING
        ):
            raise ValidationError({
                "status":
                    "این درخواست دیگر قابل ارسال کد نیست."
            })


        now = timezone.now()


        if (
            reset_request.last_code_sent_at
            and now
            < reset_request.last_code_sent_at
            + timedelta(
                seconds=getattr(
                    settings,
                    "PASSWORD_RESET_EMAIL_COOLDOWN_SECONDS",
                    60,
                )
            )
        ):
            remaining = int(
                (
                    reset_request.last_code_sent_at
                    + timedelta(
                        seconds=getattr(
                            settings,
                            "PASSWORD_RESET_EMAIL_COOLDOWN_SECONDS",
                            60,
                        )
                    )
                    - now
                ).total_seconds()
            )

            raise ValidationError({
                "email":
                    f"برای ارسال مجدد حدود {max(1, remaining)} ثانیه صبر کنید."
            })


        if (
            reset_request.send_window_started_at
            is None
            or now
            >= (
                reset_request.send_window_started_at
                + timedelta(hours=1)
            )
        ):
            reset_request.send_window_started_at = (
                now
            )

            reset_request.send_count = 0


        max_per_hour = getattr(
            settings,
            "PASSWORD_RESET_EMAIL_MAX_PER_HOUR",
            5,
        )


        if (
            reset_request.send_count
            >= max_per_hour
        ):
            raise ValidationError({
                "email":
                    "تعداد ارسال کد در این ساعت بیش از حد مجاز است."
            })


        otp = _generate_otp()


        reset_request.otp_hash = (
            make_password(
                otp
            )
        )

        reset_request.otp_expires_at = (
            now
            + timedelta(
                minutes=getattr(
                    settings,
                    "PASSWORD_RESET_OTP_TTL_MINUTES",
                    10,
                )
            )
        )

        reset_request.failed_attempts = 0

        reset_request.last_code_sent_at = (
            now
        )

        reset_request.send_count += 1

        reset_request.email_error = ""


        reset_request.save(
            update_fields=[
                "otp_hash",
                "otp_expires_at",
                "failed_attempts",
                "last_code_sent_at",
                "send_window_started_at",
                "send_count",
                "email_error",
                "updated_at",
            ]
        )


        request_id = (
            reset_request.id
        )

        email = (
            reset_request.requested_email
        )

        user_exists = bool(
            reset_request.user_id
        )


    # اگر ایمیل وجود نداشته باشد
    # هیچ ایمیلی ارسال نمی‌کنیم،
    # ولی رفتار API یکسان خواهد بود.
    if not user_exists:
        PasswordResetRequest.objects.filter(
            pk=request_id
        ).update(
            email_delivery_status=(
                PasswordResetRequest
                .EmailDeliveryStatus
                .SENT
            ),
            email_error="",
            updated_at=timezone.now(),
        )

        return (
            PasswordResetRequest.objects.get(
                pk=request_id
            )
        )


    try:
        sent_count = send_mail(
            subject=(
                "بازیابی رمز عبور "
                "پیل پروانه"
            ),
            message=(
                "کد بازیابی رمز عبور شما:\n\n"
                f"{otp}\n\n"
                "این کد تا "
                f"{getattr(settings, 'PASSWORD_RESET_OTP_TTL_MINUTES', 10)} "
                "دقیقه معتبر است."
            ),
            from_email=(
                settings.DEFAULT_FROM_EMAIL
            ),
            recipient_list=[
                email
            ],
            fail_silently=False,
        )


        if sent_count != 1:
            raise RuntimeError(
                "Email backend did not confirm delivery."
            )


    except Exception as exc:
        PasswordResetRequest.objects.filter(
            pk=request_id
        ).update(
            email_delivery_status=(
                PasswordResetRequest
                .EmailDeliveryStatus
                .FAILED
            ),
            email_error=(
                str(exc)[:2000]
            ),
            updated_at=timezone.now(),
        )

        raise ValidationError({
            "email":
                "ارسال ایمیل بازیابی ناموفق بود."
        }) from exc


    PasswordResetRequest.objects.filter(
        pk=request_id
    ).update(
        email_delivery_status=(
            PasswordResetRequest
            .EmailDeliveryStatus
            .SENT
        ),
        email_error="",
        updated_at=timezone.now(),
    )


    return (
        PasswordResetRequest.objects
        .get(
            pk=request_id
        )
    )


def verify_password_reset_otp(
    *,
    public_id,
    code,
):
    invalid_code_error = None


    with transaction.atomic():
        reset_request = (
            PasswordResetRequest.objects
            .select_for_update()
            .select_related(
                "user"
            )
            .get(
                public_id=public_id
            )
        )


        if (
            reset_request.status
            == PasswordResetRequest.Status.VERIFIED
            and reset_request.reset_expires_at
            and timezone.now()
            < reset_request.reset_expires_at
        ):
            return reset_request


        if (
            reset_request.status
            != PasswordResetRequest.Status.PENDING
        ):
            raise _generic_reset_error()


        if (
            not reset_request.user_id
        ):
            raise ValidationError({
                "code":
                    "کد تأیید نامعتبر است."
            })


        if (
            not reset_request.otp_hash
            or not reset_request.otp_expires_at
        ):
            raise _generic_reset_error()


        now = timezone.now()


        if (
            now
            >= reset_request.otp_expires_at
        ):
            raise ValidationError({
                "code":
                    "کد تأیید منقضی شده است."
            })


        max_attempts = getattr(
            settings,
            "PASSWORD_RESET_OTP_MAX_ATTEMPTS",
            5,
        )


        if (
            reset_request.failed_attempts
            >= max_attempts
        ):
            raise ValidationError({
                "code":
                    "تعداد تلاش‌ها بیش از حد مجاز است. کد جدید دریافت کنید."
            })


        if not check_password(
            str(code).strip(),
            reset_request.otp_hash,
        ):
            reset_request.failed_attempts += 1

            remaining = max(
                0,
                max_attempts
                - reset_request.failed_attempts,
            )

            reset_request.save(
                update_fields=[
                    "failed_attempts",
                    "updated_at",
                ]
            )

            invalid_code_error = (
                f"کد اشتباه است. "
                f"{remaining} تلاش باقی مانده."
            )

        else:
            reset_request.status = (
                PasswordResetRequest
                .Status
                .VERIFIED
            )

            reset_request.verified_at = (
                now
            )

            reset_request.reset_expires_at = (
                now
                + timedelta(
                    minutes=getattr(
                        settings,
                        "PASSWORD_RESET_VERIFIED_TTL_MINUTES",
                        15,
                    )
                )
            )

            reset_request.otp_hash = ""
            reset_request.otp_expires_at = None
            reset_request.failed_attempts = 0


            reset_request.save(
                update_fields=[
                    "status",
                    "verified_at",
                    "reset_expires_at",
                    "otp_hash",
                    "otp_expires_at",
                    "failed_attempts",
                    "updated_at",
                ]
            )


    if invalid_code_error:
        raise ValidationError({
            "code":
                invalid_code_error
        })


    return reset_request


@transaction.atomic
def set_new_password(
    *,
    public_id,
    new_password,
):
    reset_request = (
        PasswordResetRequest.objects
        .select_for_update()
        .select_related(
            "user"
        )
        .get(
            public_id=public_id
        )
    )


    now = timezone.now()


    if (
        reset_request.status
        != PasswordResetRequest.Status.VERIFIED
        or not reset_request.user_id
        or not reset_request.reset_expires_at
        or now
        >= reset_request.reset_expires_at
    ):
        raise _generic_reset_error()


    user = (
        User.objects
        .select_for_update()
        .get(
            pk=reset_request.user_id
        )
    )


    validate_password(
        new_password,
        user=user,
    )


    if user.check_password(
        new_password
    ):
        raise ValidationError({
            "new_password":
                "رمز جدید نباید با رمز فعلی یکسان باشد."
        })


    user.set_password(
        new_password
    )

    user.save(
        update_fields=[
            "password",
        ]
    )


    reset_request.status = (
        PasswordResetRequest
        .Status
        .USED
    )

    reset_request.used_at = (
        now
    )

    reset_request.reset_expires_at = (
        None
    )


    reset_request.save(
        update_fields=[
            "status",
            "used_at",
            "reset_expires_at",
            "updated_at",
        ]
    )


    PasswordResetRequest.objects.filter(
        user=user,
        status__in=[
            PasswordResetRequest.Status.PENDING,
            PasswordResetRequest.Status.VERIFIED,
        ],
    ).exclude(
        pk=reset_request.pk
    ).update(
        status=(
            PasswordResetRequest
            .Status
            .INVALIDATED
        ),
        updated_at=now,
    )


    return user