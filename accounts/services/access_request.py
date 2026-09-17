import secrets
import uuid
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import (
    check_password,
    make_password,
)
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import (
    validate_password,
)
from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)
from django.core.mail import send_mail
from django.db import (
    IntegrityError,
    transaction,
)
from django.utils import timezone

from accounts.models import (
    AccessRequest,
    User,
)


ALLOWED_ROLES = {
    "organization_admin",
    "scheduler",
    "crm_operator",
    "viewer",
}


def _normalize_email(email):
    return User.objects.normalize_email(
        email.strip()
    )


def _generate_otp():
    return f"{secrets.randbelow(1_000_000):06d}"


def _validate_actor_organization(
    *,
    actor,
    organization,
):
    if actor.is_superuser:
        return

    if (
        actor.organization_id
        != organization.id
    ):
        raise PermissionDenied(
            "اجازه مدیریت درخواست‌های این مجموعه را ندارید."
        )


def _split_name(name):
    parts = (
        name.strip()
        .split(
            maxsplit=1
        )
    )

    first_name = (
        parts[0]
        if parts
        else ""
    )

    last_name = (
        parts[1]
        if len(parts) > 1
        else ""
    )

    return (
        first_name,
        last_name,
    )


@transaction.atomic
def create_access_request(
    *,
    organization,
    name,
    username,
    email,
    mobile,
    password,
    position="",
    operation_id=None,
):
    if not organization.is_active:
        raise ValidationError({
            "organization":
                "این مجموعه غیرفعال است."
        })


    name = name.strip()

    username = username.strip()

    email = _normalize_email(
        email
    )

    mobile = mobile.strip()

    position = position.strip()


    if not name:
        raise ValidationError({
            "name":
                "نام و نام خانوادگی الزامی است."
        })


    if not username:
        raise ValidationError({
            "username":
                "نام کاربری الزامی است."
        })


    if operation_id is None:
        operation_id = uuid.uuid4()


    existing_operation = (
        AccessRequest.objects
        .filter(
            operation_id=operation_id
        )
        .first()
    )


    if existing_operation:
        if (
            existing_operation
            .organization_id
            != organization.id
        ):
            raise ValidationError({
                "operation_id":
                    "شناسه عملیات معتبر نیست."
            })

        return existing_operation


    duplicate_user = (
        User.objects.filter(
            username__iexact=username
        ).exists()
    )

    if duplicate_user:
        raise ValidationError({
            "username":
                "این نام کاربری قبلاً استفاده شده است."
        })


    if (
        User.objects
        .filter(
            email__iexact=email
        )
        .exists()
    ):
        raise ValidationError({
            "email":
                "این ایمیل قبلاً استفاده شده است."
        })


    if (
        User.objects
        .filter(
            mobile=mobile
        )
        .exists()
    ):
        raise ValidationError({
            "mobile":
                "این شماره موبایل قبلاً استفاده شده است."
        })


    open_requests = (
        AccessRequest.objects
        .filter(
            status__in=[
                AccessRequest.Status.PENDING_EMAIL,
                AccessRequest.Status.EMAIL_SEND_FAILED,
                AccessRequest.Status.PENDING_APPROVAL,
            ]
        )
    )


    if (
        open_requests
        .filter(
            username__iexact=username
        )
        .exists()
    ):
        raise ValidationError({
            "username":
                "برای این نام کاربری یک درخواست باز وجود دارد."
        })


    if (
        open_requests
        .filter(
            email__iexact=email
        )
        .exists()
    ):
        raise ValidationError({
            "email":
                "برای این ایمیل یک درخواست باز وجود دارد."
        })


    if (
        open_requests
        .filter(
            mobile=mobile
        )
        .exists()
    ):
        raise ValidationError({
            "mobile":
                "برای این موبایل یک درخواست باز وجود دارد."
        })


    first_name, last_name = (
        _split_name(name)
    )


    candidate = User(
        organization=organization,
        username=username,
        email=email,
        mobile=mobile,
        first_name=first_name,
        last_name=last_name,
        position=position,
    )


    try:
        validate_password(
            password,
            user=candidate,
        )

    except ValidationError as exc:
        raise ValidationError({
            "password":
                list(exc.messages)
        }) from exc


    request = AccessRequest(
        organization=organization,
        operation_id=operation_id,
        name=name,
        username=username,
        email=email,
        mobile=mobile,
        position=position,
        password_hash=(
            make_password(
                password
            )
        ),
        status=(
            AccessRequest
            .Status
            .PENDING_EMAIL
        ),
    )


    try:
        request.full_clean()
        request.save()

    except IntegrityError as exc:
        raise ValidationError({
            "detail":
                "یک درخواست مشابه هم‌زمان ثبت شده است."
        }) from exc


    return request


def send_access_request_otp(
    *,
    access_request_id,
):
    with transaction.atomic():
        request = (
            AccessRequest.objects
            .select_for_update()
            .select_related(
                "organization"
            )
            .get(
                pk=access_request_id
            )
        )

        if (
            request.status
            not in {
                AccessRequest.Status.PENDING_EMAIL,
                AccessRequest.Status.EMAIL_SEND_FAILED,
            }
        ):
            raise ValidationError({
                "status":
                    "این درخواست دیگر در مرحله تأیید ایمیل نیست."
            })

        now = timezone.now()

        if (
            request.next_code_send_at
            and now
            < request.next_code_send_at
        ):
            seconds = max(
                1,
                int(
                    (
                        request.next_code_send_at
                        - now
                    ).total_seconds()
                ),
            )

            raise ValidationError({
                "email":
                    f"برای ارسال مجدد حدود {seconds} ثانیه صبر کنید."
            })

        if (
            request.send_window_started_at is None
            or now
            >= request.send_window_started_at
            + timedelta(hours=1)
        ):
            request.send_window_started_at = (
                now
            )

            request.send_count = 0

        max_per_hour = getattr(
            settings,
            "ACCESS_REQUEST_EMAIL_MAX_PER_HOUR",
            5,
        )

        if (
            request.send_count
            >= max_per_hour
        ):
            raise ValidationError({
                "email":
                    "تعداد ارسال کد در این ساعت بیش از حد مجاز است."
            })

        otp = _generate_otp()

        request.otp_hash = (
            make_password(
                otp
            )
        )

        request.otp_expires_at = (
            now
            + timedelta(
                minutes=getattr(
                    settings,
                    "ACCESS_REQUEST_OTP_TTL_MINUTES",
                    10,
                )
            )
        )

        request.failed_attempts = 0
        request.last_code_sent_at = now

        request.next_code_send_at = (
            now
            + timedelta(
                seconds=getattr(
                    settings,
                    "ACCESS_REQUEST_EMAIL_COOLDOWN_SECONDS",
                    60,
                )
            )
        )

        request.send_count += 1

        request.email_delivery_status = (
            AccessRequest
            .EmailDeliveryStatus
            .SENDING
        )

        request.email_error = ""

        request.status = (
            AccessRequest
            .Status
            .PENDING_EMAIL
        )

        request.save(
            update_fields=[
                "otp_hash",
                "otp_expires_at",
                "failed_attempts",
                "last_code_sent_at",
                "next_code_send_at",
                "send_window_started_at",
                "send_count",
                "email_delivery_status",
                "email_error",
                "status",
                "updated_at",
            ]
        )

        request_id = request.id
        recipient_email = request.email
        recipient_name = request.name
        organization_name = (
            request.organization.name
        )

    try:
        sent_count = send_mail(
            subject=(
                "کد تأیید ثبت‌نام "
                "پیل پروانه"
            ),
            message=(
                f"{recipient_name} عزیز\n\n"
                f"کد تأیید شما:\n\n"
                f"{otp}\n\n"
                "این کد تا "
                f"{getattr(settings, 'ACCESS_REQUEST_OTP_TTL_MINUTES', 10)} "
                "دقیقه معتبر است.\n\n"
                f"مجموعه: {organization_name}"
            ),
            from_email=(
                settings.DEFAULT_FROM_EMAIL
            ),
            recipient_list=[
                recipient_email
            ],
            fail_silently=False,
        )

        if sent_count != 1:
            raise RuntimeError(
                "Email backend did not confirm delivery."
            )

    except Exception as exc:
        AccessRequest.objects.filter(
            pk=request_id
        ).update(
            status=(
                AccessRequest
                .Status
                .EMAIL_SEND_FAILED
            ),
            email_delivery_status=(
                AccessRequest
                .EmailDeliveryStatus
                .FAILED
            ),
            email_error=str(exc)[:2000],
            updated_at=timezone.now(),
        )

        raise ValidationError({
            "email":
                "ارسال ایمیل ناموفق بود. دوباره تلاش کنید."
        }) from exc

    AccessRequest.objects.filter(
        pk=request_id
    ).update(
        email_delivery_status=(
            AccessRequest
            .EmailDeliveryStatus
            .SENT
        ),
        email_error="",
        updated_at=timezone.now(),
    )

    return (
        AccessRequest.objects
        .select_related(
            "organization"
        )
        .get(
            pk=request_id
        )
    )


def verify_access_request_email(
    *,
    public_id,
    code,
):
    invalid_code_error = None

    with transaction.atomic():
        request = (
            AccessRequest.objects
            .select_for_update()
            .get(
                public_id=public_id
            )
        )

        if (
            request.status
            == AccessRequest.Status.PENDING_APPROVAL
            and request.email_verified_at
        ):
            return request

        if (
            request.status
            not in {
                AccessRequest.Status.PENDING_EMAIL,
                AccessRequest.Status.EMAIL_SEND_FAILED,
            }
        ):
            raise ValidationError({
                "status":
                    "این درخواست در مرحله تأیید ایمیل نیست."
            })

        if (
            not request.otp_hash
            or not request.otp_expires_at
        ):
            raise ValidationError({
                "code":
                    "کد تأییدی برای این درخواست وجود ندارد."
            })

        now = timezone.now()

        if now >= request.otp_expires_at:
            raise ValidationError({
                "code":
                    "کد تأیید منقضی شده است."
            })

        max_attempts = getattr(
            settings,
            "ACCESS_REQUEST_OTP_MAX_ATTEMPTS",
            5,
        )

        if (
            request.failed_attempts
            >= max_attempts
        ):
            raise ValidationError({
                "code":
                    "تعداد تلاش‌ها بیش از حد مجاز است. کد جدید دریافت کنید."
            })

        code = str(code).strip()

        if not check_password(
            code,
            request.otp_hash,
        ):
            request.failed_attempts += 1

            remaining = max(
                0,
                max_attempts
                - request.failed_attempts,
            )

            request.save(
                update_fields=[
                    "failed_attempts",
                    "updated_at",
                ]
            )

            invalid_code_error = (
                f"کد تأیید اشتباه است. "
                f"{remaining} تلاش باقی مانده."
            )

        else:
            request.status = (
                AccessRequest
                .Status
                .PENDING_APPROVAL
            )

            request.email_verified_at = (
                now
            )

            request.otp_hash = ""
            request.otp_expires_at = None
            request.failed_attempts = 0

            request.save(
                update_fields=[
                    "status",
                    "email_verified_at",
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

    return request


@transaction.atomic
def approve_access_request(
    *,
    access_request_id,
    actor,
    role_name,
    review_note="",
):
    request = (
        AccessRequest.objects
        .select_for_update()
        .select_related(
            "organization",
            "approved_user",
        )
        .get(
            pk=access_request_id
        )
    )


    _validate_actor_organization(
        actor=actor,
        organization=(
            request.organization
        ),
    )


    if (
        request.status
        == AccessRequest.Status.APPROVED
        and request.approved_user_id
    ):
        return request.approved_user


    if (
        request.status
        != AccessRequest.Status.PENDING_APPROVAL
        or not request.email_verified_at
    ):
        raise ValidationError({
            "status":
                "ایمیل این درخواست هنوز تأیید نشده است."
        })


    if role_name not in ALLOWED_ROLES:
        raise ValidationError({
            "role":
                "نقش انتخاب‌شده معتبر نیست."
        })


    try:
        role = Group.objects.get(
            name=role_name
        )

    except Group.DoesNotExist as exc:
        raise ValidationError({
            "role":
                "نقش در سیستم ساخته نشده است. ابتدا sync_roles را اجرا کنید."
        }) from exc


    if (
        User.objects
        .filter(
            username__iexact=(
                request.username
            )
        )
        .exists()
    ):
        raise ValidationError({
            "username":
                "این نام کاربری قبلاً استفاده شده است."
        })


    if (
        User.objects
        .filter(
            email__iexact=(
                request.email
            )
        )
        .exists()
    ):
        raise ValidationError({
            "email":
                "این ایمیل قبلاً استفاده شده است."
        })


    if (
        User.objects
        .filter(
            mobile=request.mobile
        )
        .exists()
    ):
        raise ValidationError({
            "mobile":
                "این شماره موبایل قبلاً استفاده شده است."
        })


    first_name, last_name = (
        _split_name(
            request.name
        )
    )


    user = User(
        organization=(
            request.organization
        ),
        username=(
            request.username
        ),
        email=(
            request.email
        ),
        mobile=(
            request.mobile
        ),
        position=(
            request.position
        ),
        first_name=first_name,
        last_name=last_name,
        email_verified_at=(
            request.email_verified_at
        ),
        is_active=True,
        is_staff=False,
    )


    # رمز قبلاً با الگوریتم Django
    # hash شده و plaintext ذخیره نشده است.
    user.password = (
        request.password_hash
    )


    try:
        user.full_clean()
        user.save()

    except IntegrityError as exc:
        raise ValidationError({
            "detail":
                "اطلاعات این حساب هم‌زمان توسط کاربر دیگری استفاده شده است."
        }) from exc


    user.groups.add(
        role
    )


    now = timezone.now()


    request.status = (
        AccessRequest
        .Status
        .APPROVED
    )

    request.reviewed_by = actor

    request.reviewed_at = now

    request.approved_user = user

    request.review_note = (
        review_note.strip()
    )


    request.save(
        update_fields=[
            "status",
            "reviewed_by",
            "reviewed_at",
            "approved_user",
            "review_note",
            "updated_at",
        ]
    )


    return user


@transaction.atomic
def reject_access_request(
    *,
    access_request_id,
    actor,
    review_note,
):
    request = (
        AccessRequest.objects
        .select_for_update()
        .select_related(
            "organization"
        )
        .get(
            pk=access_request_id
        )
    )


    _validate_actor_organization(
        actor=actor,
        organization=(
            request.organization
        ),
    )


    if (
        request.status
        in {
            AccessRequest.Status.APPROVED,
            AccessRequest.Status.REJECTED,
        }
    ):
        raise ValidationError({
            "status":
                "این درخواست قبلاً تعیین تکلیف شده است."
        })


    review_note = (
        review_note.strip()
    )


    if not review_note:
        raise ValidationError({
            "review_note":
                "ثبت دلیل رد درخواست الزامی است."
        })


    request.status = (
        AccessRequest
        .Status
        .REJECTED
    )

    request.reviewed_by = actor

    request.reviewed_at = (
        timezone.now()
    )

    request.review_note = (
        review_note
    )

    # بعد از رد شدن دیگر به رمز نیازی نداریم.
    request.password_hash = ""

    request.otp_hash = ""

    request.otp_expires_at = None


    request.save(
        update_fields=[
            "status",
            "reviewed_by",
            "reviewed_at",
            "review_note",
            "password_hash",
            "otp_hash",
            "otp_expires_at",
            "updated_at",
        ]
    )


    return request