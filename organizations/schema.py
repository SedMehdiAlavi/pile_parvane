from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
)

from organizations.serializers import (
    OrganizationSerializer,
)
from organizations.views import OrganizationViewSet


extend_schema_view(
    list=extend_schema(
        tags=["Organizations"],
        summary="فهرست مجموعه‌ها",
        responses={
            200: OrganizationSerializer(many=True),
        },
    ),
    retrieve=extend_schema(
        tags=["Organizations"],
        summary="جزئیات مجموعه",
        responses={
            200: OrganizationSerializer,
        },
    ),
    create=extend_schema(
        tags=["Organizations"],
        summary="ایجاد مجموعه",
        request=OrganizationSerializer,
        responses={
            201: OrganizationSerializer,
        },
    ),
    update=extend_schema(
        tags=["Organizations"],
        summary="ویرایش کامل مجموعه",
        request=OrganizationSerializer,
        responses={
            200: OrganizationSerializer,
        },
    ),
    partial_update=extend_schema(
        tags=["Organizations"],
        summary="ویرایش بخشی از اطلاعات مجموعه",
        request=OrganizationSerializer,
        responses={
            200: OrganizationSerializer,
        },
    ),
    activate=extend_schema(
        tags=["Organizations"],
        summary="فعال‌کردن مجموعه",
        request=None,
        responses={
            200: OrganizationSerializer,
        },
    ),
    deactivate=extend_schema(
        tags=["Organizations"],
        summary="غیرفعال‌کردن مجموعه",
        request=None,
        responses={
            200: OrganizationSerializer,
        },
    ),
)(OrganizationViewSet)