from rest_framework import serializers

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    extend_schema,
    extend_schema_view,
    inline_serializer,
)

from scheduling.models import Session
from scheduling.serializers import (
    SessionInstructorCreateSerializer,
    SessionInstructorReplaceSerializer,
    SessionInstructorSerializer,
    SessionInstructorUpdateSerializer,
    SessionRescheduleSerializer,
    SessionSerializer,
)
from scheduling.views import (
    SessionInstructorViewSet,
    SessionViewSet,
)


session_reschedule_preview_schema = inline_serializer(
    name="SessionReschedulePreviewResponse",
    fields={
        "session_id": serializers.IntegerField(),
        "has_conflicts": serializers.BooleanField(),
        "conflicts": serializers.ListField(
            child=serializers.DictField(),
        ),
    },
)


session_conflict_schema = inline_serializer(
    name="SessionConflictResponse",
    fields={
        "code": serializers.CharField(
            default="SESSION_CONFLICT",
        ),
        "session_id": serializers.IntegerField(),
        "has_conflicts": serializers.BooleanField(),
        "conflicts": serializers.ListField(
            child=serializers.DictField(),
        ),
    },
)


session_list_parameters = [
    OpenApiParameter(
        name="status",
        type=OpenApiTypes.STR,
        location=OpenApiParameter.QUERY,
        enum=[
            value
            for value, _ in Session.Status.choices
        ],
        description="فیلتر بر اساس وضعیت جلسه",
    ),
    OpenApiParameter(
        name="program",
        type=OpenApiTypes.INT,
        location=OpenApiParameter.QUERY,
        description="شناسه برنامه",
    ),
    OpenApiParameter(
        name="room",
        type=OpenApiTypes.INT,
        location=OpenApiParameter.QUERY,
        description="شناسه اتاق",
    ),
    OpenApiParameter(
        name="instructor",
        type=OpenApiTypes.INT,
        location=OpenApiParameter.QUERY,
        description="شناسه مربی",
    ),
    OpenApiParameter(
        name="starts_after",
        type=OpenApiTypes.DATETIME,
        location=OpenApiParameter.QUERY,
        description="حداقل زمان شروع جلسه",
    ),
    OpenApiParameter(
        name="starts_before",
        type=OpenApiTypes.DATETIME,
        location=OpenApiParameter.QUERY,
        description="حداکثر زمان شروع جلسه",
    ),
]


extend_schema_view(
    list=extend_schema(
        tags=["Sessions"],
        summary="فهرست جلسات",
        parameters=session_list_parameters,
    ),
    retrieve=extend_schema(
        tags=["Sessions"],
        summary="جزئیات جلسه",
    ),
    preview_reschedule=extend_schema(
        tags=["Sessions"],
        summary="پیش‌نمایش تغییر زمان جلسه",
        request=SessionRescheduleSerializer,
        responses={
            200: session_reschedule_preview_schema,
        },
    ),
    reschedule=extend_schema(
        tags=["Sessions"],
        summary="تغییر زمان یا اتاق جلسه",
        request=SessionRescheduleSerializer,
        responses={
            200: SessionSerializer,
            409: session_conflict_schema,
        },
    ),
    cancel=extend_schema(
        tags=["Sessions"],
        summary="لغو جلسه",
        request=None,
        responses={
            200: SessionSerializer,
        },
    ),
    complete=extend_schema(
        tags=["Sessions"],
        summary="تکمیل جلسه",
        request=None,
        responses={
            200: SessionSerializer,
        },
    ),
)(SessionViewSet)


extend_schema_view(
    list=extend_schema(
        tags=["Session Instructors"],
        summary="فهرست مربیان جلسه",
        responses={
            200: SessionInstructorSerializer(many=True),
        },
    ),
    retrieve=extend_schema(
        tags=["Session Instructors"],
        summary="جزئیات مربی جلسه",
        responses={
            200: SessionInstructorSerializer,
        },
    ),
    create=extend_schema(
        tags=["Session Instructors"],
        summary="افزودن مربی به جلسه",
        request=SessionInstructorCreateSerializer,
        responses={
            201: SessionInstructorSerializer,
            409: session_conflict_schema,
        },
    ),
    update=extend_schema(
        tags=["Session Instructors"],
        summary="ویرایش مربی جلسه",
        request=SessionInstructorUpdateSerializer,
        responses={
            200: SessionInstructorSerializer,
        },
    ),
    partial_update=extend_schema(
        tags=["Session Instructors"],
        summary="ویرایش بخشی از اطلاعات مربی جلسه",
        request=SessionInstructorUpdateSerializer,
        responses={
            200: SessionInstructorSerializer,
        },
    ),
    destroy=extend_schema(
        tags=["Session Instructors"],
        summary="حذف مربی از جلسه",
        responses={
            204: None,
        },
    ),
    replace=extend_schema(
        tags=["Session Instructors"],
        summary="جایگزینی مربی جلسه",
        request=SessionInstructorReplaceSerializer,
        responses={
            200: SessionInstructorSerializer,
            409: session_conflict_schema,
        },
    ),
)(SessionInstructorViewSet)