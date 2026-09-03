from rest_framework import serializers
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    inline_serializer,
)

from accounts.serializers import (
    MeSerializer,
    SetPasswordSerializer,
    UserSerializer,
)
from accounts.views import (
    LogoutView,
    MeView,
    UserViewSet,
)


logout_request_schema = inline_serializer(
    name="LogoutRequest",
    fields={
        "refresh": serializers.CharField(
            write_only=True,
            help_text="Refresh token کاربر",
        ),
    },
)


# Authentication

extend_schema_view(
    post=extend_schema(
        tags=["Authentication"],
        summary="ورود",
        description=(
            "نام کاربری و رمز عبور را دریافت کرده و "
            "Access Token و Refresh Token برمی‌گرداند."
        ),
    ),
)(TokenObtainPairView)


extend_schema_view(
    post=extend_schema(
        tags=["Authentication"],
        summary="دریافت Access Token جدید",
        description=(
            "با دریافت Refresh Token، یک "
            "Access Token جدید ایجاد می‌کند."
        ),
    ),
)(TokenRefreshView)


extend_schema_view(
    post=extend_schema(
        tags=["Authentication"],
        summary="خروج",
        description=(
            "Refresh Token را در Blacklist قرار می‌دهد."
        ),
        request=logout_request_schema,
        responses={
            204: None,
            400: OpenApiTypes.OBJECT,
        },
    ),
)(LogoutView)


extend_schema_view(
    get=extend_schema(
        tags=["Authentication"],
        summary="اطلاعات کاربر فعلی",
        responses={
            200: MeSerializer,
        },
    ),
)(MeView)


# Users

extend_schema_view(
    list=extend_schema(
        tags=["Users"],
        summary="فهرست کاربران",
    ),
    retrieve=extend_schema(
        tags=["Users"],
        summary="جزئیات کاربر",
        responses={
            200: UserSerializer,
        },
    ),
    create=extend_schema(
        tags=["Users"],
        summary="ایجاد کاربر",
        request=UserSerializer,
        responses={
            201: UserSerializer,
        },
    ),
    update=extend_schema(
        tags=["Users"],
        summary="ویرایش کامل کاربر",
        request=UserSerializer,
        responses={
            200: UserSerializer,
        },
    ),
    partial_update=extend_schema(
        tags=["Users"],
        summary="ویرایش بخشی از اطلاعات کاربر",
        request=UserSerializer,
        responses={
            200: UserSerializer,
        },
    ),
    activate=extend_schema(
        tags=["Users"],
        summary="فعال‌کردن کاربر",
        request=None,
        responses={
            200: UserSerializer,
        },
    ),
    deactivate=extend_schema(
        tags=["Users"],
        summary="غیرفعال‌کردن کاربر",
        description=(
            "کاربر نمی‌تواند حساب خودش را "
            "غیرفعال کند."
        ),
        request=None,
        responses={
            200: UserSerializer,
            400: OpenApiTypes.OBJECT,
        },
    ),
    set_password=extend_schema(
        tags=["Users"],
        summary="تغییر رمز عبور کاربر",
        request=SetPasswordSerializer,
        responses={
            204: None,
            400: OpenApiTypes.OBJECT,
        },
    ),
)(UserViewSet)