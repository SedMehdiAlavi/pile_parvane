from rest_framework import serializers

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    extend_schema,
    extend_schema_view,
)

from scheduling.models import Program, Session
from scheduling.serializers import (
    ProgramActivationSerializer,
    ProgramInstructorSerializer,
    ProgramSerializer,
    SessionInstructorCreateSerializer,
    SessionInstructorReplaceSerializer,
    SessionInstructorSerializer,
    SessionInstructorUpdateSerializer,
    SessionRescheduleSerializer,
    SessionSerializer,
)
from scheduling.views import (
    ProgramInstructorViewSet,
    ProgramViewSet,
    SessionInstructorViewSet,
    SessionViewSet,
)


# Shared response schemas

class ConflictItemSchema(
    serializers.Serializer
):
    type = serializers.ChoiceField(
        choices=[
            "room",
            "instructor",
            "calendar",
        ],
    )

    source = serializers.ChoiceField(
        choices=[
            "session",
            "unavailability",
            "calendar_override",
            "default_closed_day",
            "business_hours",
        ],
        required=False,
    )

    resource_id = serializers.IntegerField(
        required=False,
        allow_null=True,
    )

    resource_name = serializers.CharField()

    conflicting_session_id = (
        serializers.IntegerField(
            required=False,
            allow_null=True,
        )
    )

    unavailability_id = (
        serializers.IntegerField(
            required=False,
            allow_null=True,
        )
    )

    calendar_override_id = (
        serializers.IntegerField(
            required=False,
            allow_null=True,
        )
    )

    starts_at = serializers.DateTimeField()

    ends_at = serializers.DateTimeField()

    note = serializers.CharField(
        required=False,
        allow_blank=True,
    )


class RoomReferenceSchema(serializers.Serializer):
    id = serializers.IntegerField()
    title = serializers.CharField()


# Program response schemas

class ProgramPreviewSessionSchema(serializers.Serializer):
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    has_conflict = serializers.BooleanField()
    conflicts = ConflictItemSchema(many=True)


class ProgramPreviewResponseSchema(serializers.Serializer):
    session_count = serializers.IntegerField()
    conflict_count = serializers.IntegerField()
    has_conflicts = serializers.BooleanField()
    sessions = ProgramPreviewSessionSchema(many=True)


class ProgramActivationConflictSchema(
    ProgramPreviewResponseSchema
):
    code = serializers.CharField(
        default="SESSION_CONFLICT",
    )


class ProgramActivationResponseSchema(
    serializers.Serializer
):
    program = ProgramSerializer(read_only=True)
    created_session_count = serializers.IntegerField()
    overridden_session_count = serializers.IntegerField()
    session_ids = serializers.ListField(
        child=serializers.IntegerField(),
    )


# Session response schemas

class SessionReschedulePreviewSchema(
    serializers.Serializer
):
    session_id = serializers.IntegerField()
    room = RoomReferenceSchema()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    has_conflicts = serializers.BooleanField()
    conflicts = ConflictItemSchema(many=True)


class SessionRescheduleConflictSchema(
    SessionReschedulePreviewSchema
):
    code = serializers.CharField(
        default="SESSION_CONFLICT",
    )


class SessionInstructorConflictSchema(
    serializers.Serializer
):
    code = serializers.CharField(
        default="SESSION_CONFLICT",
    )
    session_id = serializers.IntegerField()
    has_conflicts = serializers.BooleanField()
    conflicts = ConflictItemSchema(many=True)


# Query parameters

program_list_parameters = [
    OpenApiParameter(
        name="status",
        type=OpenApiTypes.STR,
        location=OpenApiParameter.QUERY,
        enum=[
            value
            for value, _ in Program.Status.choices
        ],
        description="فیلتر بر اساس وضعیت برنامه",
    ),
    OpenApiParameter(
        name="schedule_type",
        type=OpenApiTypes.STR,
        location=OpenApiParameter.QUERY,
        enum=[
            value
            for value, _ in Program.ScheduleType.choices
        ],
        description="فیلتر بر اساس نحوه برگزاری",
    ),
    OpenApiParameter(
        name="service",
        type=OpenApiTypes.INT,
        location=OpenApiParameter.QUERY,
        description="شناسه خدمت",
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
]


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


# Programs

extend_schema_view(
    list=extend_schema(
        tags=["Programs"],
        summary="فهرست برنامه‌ها",
        parameters=program_list_parameters,
    ),
    retrieve=extend_schema(
        tags=["Programs"],
        summary="جزئیات برنامه",
        responses={
            200: ProgramSerializer,
        },
    ),
    create=extend_schema(
        tags=["Programs"],
        summary="ایجاد برنامه",
        request=ProgramSerializer,
        responses={
            201: ProgramSerializer,
        },
    ),
    update=extend_schema(
        tags=["Programs"],
        summary="ویرایش کامل برنامه",
        request=ProgramSerializer,
        responses={
            200: ProgramSerializer,
        },
    ),
    partial_update=extend_schema(
        tags=["Programs"],
        summary="ویرایش بخشی از اطلاعات برنامه",
        request=ProgramSerializer,
        responses={
            200: ProgramSerializer,
        },
    ),
    preview_sessions=extend_schema(
        tags=["Programs"],
        summary="پیش‌نمایش جلسات برنامه",
        description=(
            "جلسات و تداخل‌های احتمالی را بدون "
            "ذخیره در دیتابیس نمایش می‌دهد."
        ),
        request=None,
        responses={
            200: ProgramPreviewResponseSchema,
        },
    ),
    activate=extend_schema(
        tags=["Programs"],
        summary="فعال‌سازی برنامه",
        description=(
            "برنامه را فعال کرده و جلسات آن را "
            "پس از بررسی تداخل‌ها ایجاد می‌کند."
        ),
        request=ProgramActivationSerializer,
        responses={
            201: ProgramActivationResponseSchema,
            409: ProgramActivationConflictSchema,
        },
    ),
)(ProgramViewSet)


# Program instructors

extend_schema_view(
    list=extend_schema(
        tags=["Program Instructors"],
        summary="فهرست مربیان برنامه",
        responses={
            200: ProgramInstructorSerializer(many=True),
        },
    ),
    retrieve=extend_schema(
        tags=["Program Instructors"],
        summary="جزئیات مربی برنامه",
        responses={
            200: ProgramInstructorSerializer,
        },
    ),
    create=extend_schema(
        tags=["Program Instructors"],
        summary="افزودن مربی به برنامه",
        request=ProgramInstructorSerializer,
        responses={
            201: ProgramInstructorSerializer,
        },
    ),
    update=extend_schema(
        tags=["Program Instructors"],
        summary="ویرایش کامل مربی برنامه",
        request=ProgramInstructorSerializer,
        responses={
            200: ProgramInstructorSerializer,
        },
    ),
    partial_update=extend_schema(
        tags=["Program Instructors"],
        summary="ویرایش بخشی از اطلاعات مربی برنامه",
        request=ProgramInstructorSerializer,
        responses={
            200: ProgramInstructorSerializer,
        },
    ),
    destroy=extend_schema(
        tags=["Program Instructors"],
        summary="حذف مربی از برنامه",
        responses={
            204: None,
        },
    ),
)(ProgramInstructorViewSet)


# Sessions

extend_schema_view(
    list=extend_schema(
        tags=["Sessions"],
        summary="فهرست جلسات",
        parameters=session_list_parameters,
    ),
    retrieve=extend_schema(
        tags=["Sessions"],
        summary="جزئیات جلسه",
        responses={
            200: SessionSerializer,
        },
    ),
    preview_reschedule=extend_schema(
        tags=["Sessions"],
        summary="پیش‌نمایش تغییر زمان جلسه",
        request=SessionRescheduleSerializer,
        responses={
            200: SessionReschedulePreviewSchema,
        },
    ),
    reschedule=extend_schema(
        tags=["Sessions"],
        summary="تغییر زمان یا اتاق جلسه",
        request=SessionRescheduleSerializer,
        responses={
            200: SessionSerializer,
            409: SessionRescheduleConflictSchema,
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


# Session instructors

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
            409: SessionInstructorConflictSchema,
        },
    ),
    update=extend_schema(
        tags=["Session Instructors"],
        summary="ویرایش کامل مربی جلسه",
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
            409: SessionInstructorConflictSchema,
        },
    ),
)(SessionInstructorViewSet)