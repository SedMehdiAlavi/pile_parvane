from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    extend_schema,
    extend_schema_view,
)

from crm.models import Lead
from crm.serializers import (
    LeadAssignSerializer,
    LeadFollowUpSerializer,
    LeadSerializer,
    LeadStatusSerializer,
)
from crm.views import LeadViewSet


lead_list_parameters = [
    OpenApiParameter(
        name="status",
        type=OpenApiTypes.STR,
        location=OpenApiParameter.QUERY,
        enum=[
            value
            for value, _ in Lead.Status.choices
        ],
        description="فیلتر بر اساس وضعیت لید",
    ),
    OpenApiParameter(
        name="source",
        type=OpenApiTypes.STR,
        location=OpenApiParameter.QUERY,
        enum=[
            value
            for value, _ in Lead.Source.choices
        ],
        description="فیلتر بر اساس منبع لید",
    ),
    OpenApiParameter(
        name="assigned_to",
        type=OpenApiTypes.INT,
        location=OpenApiParameter.QUERY,
        description="شناسه مسئول پیگیری",
    ),
    OpenApiParameter(
        name="interested_service",
        type=OpenApiTypes.INT,
        location=OpenApiParameter.QUERY,
        description="شناسه دسته‌بندی خدمات مورد علاقه",
    ),
    OpenApiParameter(
        name="follow_up",
        type=OpenApiTypes.STR,
        location=OpenApiParameter.QUERY,
        enum=[
            "due",
            "upcoming",
            "none",
        ],
        description=(
            "وضعیت زمان پیگیری: سررسیدشده، "
            "آینده یا بدون زمان پیگیری"
        ),
    ),
]


extend_schema_view(
    list=extend_schema(
        tags=["Leads"],
        summary="فهرست لیدها",
        parameters=lead_list_parameters,
        responses={
            200: LeadSerializer(many=True),
        },
    ),
    retrieve=extend_schema(
        tags=["Leads"],
        summary="جزئیات لید",
        responses={
            200: LeadSerializer,
        },
    ),
    create=extend_schema(
        tags=["Leads"],
        summary="ایجاد لید",
        request=LeadSerializer,
        responses={
            201: LeadSerializer,
        },
    ),
    update=extend_schema(
        tags=["Leads"],
        summary="ویرایش کامل لید",
        request=LeadSerializer,
        responses={
            200: LeadSerializer,
        },
    ),
    partial_update=extend_schema(
        tags=["Leads"],
        summary="ویرایش بخشی از اطلاعات لید",
        request=LeadSerializer,
        responses={
            200: LeadSerializer,
        },
    ),
    assign=extend_schema(
        tags=["Leads"],
        summary="تعیین مسئول پیگیری لید",
        request=LeadAssignSerializer,
        responses={
            200: LeadSerializer,
        },
    ),
    change_status=extend_schema(
        tags=["Leads"],
        summary="تغییر وضعیت لید",
        request=LeadStatusSerializer,
        responses={
            200: LeadSerializer,
        },
    ),
    schedule_follow_up=extend_schema(
        tags=["Leads"],
        summary="تنظیم زمان پیگیری لید",
        request=LeadFollowUpSerializer,
        responses={
            200: LeadSerializer,
        },
    ),
)(LeadViewSet)