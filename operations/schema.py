from rest_framework import serializers

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    extend_schema,
    extend_schema_field,
    extend_schema_view,
    inline_serializer,
)

from operations.serializers import (
    InstructorCreateSerializer,
    InstructorSerializer,
    OrganizationInstructorSerializer,
    RoomSerializer,
    ServiceSerializer,
)
from operations.views import (
    InstructorViewSet,
    RoomViewSet,
    ServiceViewSet,
)


is_active_parameter = OpenApiParameter(
    name="is_active",
    type=OpenApiTypes.BOOL,
    location=OpenApiParameter.QUERY,
    description=(
        "فیلتر وضعیت فعال بودن؛ "
        "مقادیر مجاز: true، false، 1 یا 0"
    ),
)


membership_request_schema = inline_serializer(
    name="InstructorMembershipStateRequest",
    fields={
        "organization_id": serializers.IntegerField(
            required=False,
            min_value=1,
            help_text=(
                "شناسه مجموعه؛ ارسال این فیلد برای "
                "Superuser الزامی است."
            ),
        ),
    },
)


# مشخص‌کردن نوع SerializerMethodField مربوط به membership
extend_schema_field(
    OrganizationInstructorSerializer(
        allow_null=True,
    )
)(
    InstructorSerializer.get_membership
)


# Services

extend_schema_view(
    list=extend_schema(
        tags=["Services"],
        summary="فهرست دسته‌بندی خدمات",
        parameters=[
            is_active_parameter,
        ],
    ),
    retrieve=extend_schema(
        tags=["Services"],
        summary="جزئیات دسته‌بندی خدمات",
        responses={
            200: ServiceSerializer,
        },
    ),
    create=extend_schema(
        tags=["Services"],
        summary="ایجاد دسته‌بندی خدمات",
        request=ServiceSerializer,
        responses={
            201: ServiceSerializer,
        },
    ),
    update=extend_schema(
        tags=["Services"],
        summary="ویرایش کامل دسته‌بندی خدمات",
        request=ServiceSerializer,
        responses={
            200: ServiceSerializer,
        },
    ),
    partial_update=extend_schema(
        tags=["Services"],
        summary="ویرایش بخشی از اطلاعات دسته‌بندی خدمات",
        request=ServiceSerializer,
        responses={
            200: ServiceSerializer,
        },
    ),
    activate=extend_schema(
        tags=["Services"],
        summary="فعال‌کردن دسته‌بندی خدمات",
        request=None,
        responses={
            200: ServiceSerializer,
        },
    ),
    deactivate=extend_schema(
        tags=["Services"],
        summary="غیرفعال‌کردن دسته‌بندی خدمات",
        request=None,
        responses={
            200: ServiceSerializer,
        },
    ),
)(ServiceViewSet)


# Rooms

extend_schema_view(
    list=extend_schema(
        tags=["Rooms"],
        summary="فهرست اتاق‌ها",
        parameters=[
            is_active_parameter,
            OpenApiParameter(
                name="min_capacity",
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                description="حداقل ظرفیت اتاق",
            ),
        ],
    ),
    retrieve=extend_schema(
        tags=["Rooms"],
        summary="جزئیات اتاق",
        responses={
            200: RoomSerializer,
        },
    ),
    create=extend_schema(
        tags=["Rooms"],
        summary="ایجاد اتاق",
        request=RoomSerializer,
        responses={
            201: RoomSerializer,
        },
    ),
    update=extend_schema(
        tags=["Rooms"],
        summary="ویرایش کامل اتاق",
        request=RoomSerializer,
        responses={
            200: RoomSerializer,
        },
    ),
    partial_update=extend_schema(
        tags=["Rooms"],
        summary="ویرایش بخشی از اطلاعات اتاق",
        request=RoomSerializer,
        responses={
            200: RoomSerializer,
        },
    ),
    activate=extend_schema(
        tags=["Rooms"],
        summary="فعال‌کردن اتاق",
        request=None,
        responses={
            200: RoomSerializer,
        },
    ),
    deactivate=extend_schema(
        tags=["Rooms"],
        summary="غیرفعال‌کردن اتاق",
        request=None,
        responses={
            200: RoomSerializer,
        },
    ),
)(RoomViewSet)


# Instructors

extend_schema_view(
    list=extend_schema(
        tags=["Instructors"],
        summary="فهرست مربیان",
        parameters=[
            OpenApiParameter(
                name="organization",
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                description=(
                    "فیلتر مجموعه؛ فقط برای Superuser"
                ),
            ),
            is_active_parameter,
            OpenApiParameter(
                name="membership_active",
                type=OpenApiTypes.BOOL,
                location=OpenApiParameter.QUERY,
                description=(
                    "فیلتر وضعیت همکاری مربی با مجموعه؛ "
                    "مقادیر مجاز: true، false، 1 یا 0"
                ),
            ),
        ],
    ),
    retrieve=extend_schema(
        tags=["Instructors"],
        summary="جزئیات مربی",
        responses={
            200: InstructorSerializer,
        },
    ),
    create=extend_schema(
        tags=["Instructors"],
        summary="ایجاد مربی یا افزودن او به مجموعه",
        request=InstructorCreateSerializer,
        responses={
            201: InstructorSerializer,
        },
    ),
    update=extend_schema(
        tags=["Instructors"],
        summary="ویرایش کامل اطلاعات مربی",
        request=InstructorSerializer,
        responses={
            200: InstructorSerializer,
        },
    ),
    partial_update=extend_schema(
        tags=["Instructors"],
        summary="ویرایش بخشی از اطلاعات مربی",
        request=InstructorSerializer,
        responses={
            200: InstructorSerializer,
        },
    ),
    activate_membership=extend_schema(
        tags=["Instructors"],
        summary="فعال‌کردن همکاری مربی با مجموعه",
        request=membership_request_schema,
        responses={
            200: OrganizationInstructorSerializer,
        },
    ),
    deactivate_membership=extend_schema(
        tags=["Instructors"],
        summary="غیرفعال‌کردن همکاری مربی با مجموعه",
        request=membership_request_schema,
        responses={
            200: OrganizationInstructorSerializer,
        },
    ),
    activate=extend_schema(
        tags=["Instructors"],
        summary="فعال‌کردن مربی در سطح سیستم",
        request=None,
        responses={
            200: InstructorSerializer,
        },
    ),
    deactivate=extend_schema(
        tags=["Instructors"],
        summary="غیرفعال‌کردن مربی در سطح سیستم",
        request=None,
        responses={
            200: InstructorSerializer,
        },
    ),
)(InstructorViewSet)