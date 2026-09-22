from rest_framework import filters, mixins, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from core.api import OrganizationScopedQuerysetMixin
from scheduling.models import Program
from scheduling.permissions import ProgramPermission
from scheduling.serializers import ProgramSerializer

from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response

from scheduling.serializers import (
    ProgramActivationSerializer,
    ProgramSerializer,
    ProgramExtensionSerializer,
    ProgramScheduleSuggestionRequestSerializer,
)
from scheduling.services import (
    SessionConflictError,
    activate_program,
    preview_program_sessions,
    extend_program,
    preview_program_extension,
    update_active_program,
    suggest_program_schedules,
)


class ProgramViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = (
        Program.objects
        .select_related(
            "organization",
            "service",
            "room",
            "created_by",
            "type",
        )
        .order_by("id")
    )

    serializer_class = ProgramSerializer

    permission_classes = [
        IsAuthenticated,
        ProgramPermission,
    ]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = ["title"]

    ordering_fields = [
        "id",
        "title",
        "start_date",
        "start_time",
        "created_at",
    ]

    ordering = ["id"]

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params

        status_value = params.get("status")
        program_type = params.get("program_type")
        type_id = self._get_integer_param(
            "type"
        )

        service_id = self._get_integer_param("service")
        room_id = self._get_integer_param("room")
        instructor_id = self._get_integer_param(
            "instructor"
        )

        valid_statuses = {
            value for value, _ in Program.Status.choices
        }

        valid_types = {
            value for value, _ in Program.ProgramType.choices
        }

        if status_value:
            if status_value not in valid_statuses:
                raise ValidationError({
                    "status": "وضعیت برنامه معتبر نیست."
                })

            queryset = queryset.filter(
                status=status_value,
            )

        if program_type:
            if program_type not in valid_types:
                raise ValidationError({
                    "program_type": (
                        "نوع برنامه معتبر نیست."
                    )
                })

            queryset = queryset.filter(
                program_type=program_type,
            )

        if service_id is not None:
            queryset = queryset.filter(
                service_id=service_id,
            )

        if room_id is not None:
            queryset = queryset.filter(
                room_id=room_id,
            )

        if instructor_id is not None:
            queryset = queryset.filter(
                instructor_assignments__instructor_id=(
                    instructor_id
                )
            )
            
        if type_id is not None:
            queryset = queryset.filter(
                type_id=type_id
            )

        return queryset.distinct()

    def _get_integer_param(self, name):
        value = self.request.query_params.get(name)

        if value in (None, ""):
            return None

        try:
            value = int(value)
        except (TypeError, ValueError) as exc:
            raise ValidationError({
                name: "این مقدار باید عدد صحیح باشد."
            }) from exc

        if value < 1:
            raise ValidationError({
                name: "شناسه باید بزرگ‌تر از صفر باشد."
            })

        return value

    def update(self, request, *args, **kwargs):
        program = self.get_object()

        if program.status == Program.Status.DRAFT:
            return super().update(
                request,
                *args,
                **kwargs,
            )

        if program.status != Program.Status.ACTIVE:
            raise ValidationError({
                "status": (
                    "فقط برنامهٔ پیش‌نویس یا فعال قابل ویرایش است."
                )
            })

        partial = kwargs.pop("partial", False)
        serializer = self.get_serializer(
            program,
            data=request.data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)

        try:
            result = update_active_program(
                program_id=program.id,
                validated_data=serializer.validated_data,
                actor=request.user,
            )
        except SessionConflictError as exc:
            return Response(
                {
                    "code": "SESSION_CONFLICT",
                    "detail": (
                        "ویرایش برنامهٔ فعال با تداخل زمانی مواجه است. "
                        "زمان یا منابع را تغییر دهید."
                    ),
                    **exc.preview,
                },
                status=status.HTTP_409_CONFLICT,
            )
        except DjangoValidationError as exc:
            detail = (
                exc.message_dict
                if hasattr(exc, "message_dict")
                else {"detail": exc.messages}
            )
            raise ValidationError(detail) from exc

        return Response(
            {
                **ProgramSerializer(
                    result["program"],
                    context=self.get_serializer_context(),
                ).data,
                "sync_result": {
                    "updated_session_count": result["updated_session_count"],
                    "created_session_count": result["created_session_count"],
                    "cancelled_session_count": result["cancelled_session_count"],
                },
            },
            status=status.HTTP_200_OK,
        )
        

    @action(
        detail=True,
        methods=["post"],
        url_path="suggest-schedule",
    )
    def suggest_schedule(self, request, pk=None):
        program = self.get_object()
        serializer = ProgramScheduleSuggestionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            suggestions = suggest_program_schedules(
                program=program,
                **serializer.validated_data,
            )
        except DjangoValidationError as exc:
            detail = (
                exc.message_dict
                if hasattr(exc, "message_dict")
                else {"detail": exc.messages}
            )
            raise ValidationError(detail) from exc

        return Response({
            "program_id": program.id,
            "suggestions": suggestions,
        })

    @action(
    detail=True,
    methods=["post"],
    url_path="preview-sessions",
    )
    def preview_sessions(self, request, pk=None):
        program = self.get_object()

        try:
            preview = preview_program_sessions(program)
        except DjangoValidationError as exc:
            detail = (
                exc.message_dict
                if hasattr(exc, "message_dict")
                else {"detail": exc.messages}
            )
            raise ValidationError(detail) from exc

        return Response(
            preview,
            status=status.HTTP_200_OK,
        )


    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        program = self.get_object()

        input_serializer = ProgramActivationSerializer(
            data=request.data,
        )
        input_serializer.is_valid(raise_exception=True)

        try:
            result = activate_program(
                program_id=program.id,
                actor=request.user,
                **input_serializer.validated_data,
            )

        except SessionConflictError as exc:
            return Response(
                {
                    "code": "SESSION_CONFLICT",
                    **exc.preview,
                },
                status=status.HTTP_409_CONFLICT,
            )

        except DjangoValidationError as exc:
            detail = (
                exc.message_dict
                if hasattr(exc, "message_dict")
                else {"detail": exc.messages}
            )
            raise ValidationError(detail) from exc

        return Response(
            {
                "program": ProgramSerializer(
                    result["program"],
                    context=self.get_serializer_context(),
                ).data,
                "created_session_count": len(
                    result["created_sessions"]
                ),
                "overridden_session_count": (
                    result["overridden_session_count"]
                ),
                "session_ids": [
                    session.id
                    for session in result["created_sessions"]
                ],
            },
            status=status.HTTP_201_CREATED,
        )
        
    @action(
        detail=True,
        methods=["post"],
        url_path="preview-extension",
    )
    def preview_extension(
        self,
        request,
        pk=None,
    ):
        program = self.get_object()

        serializer = (
            ProgramExtensionSerializer(
                data=request.data
            )
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            preview = (
                preview_program_extension(
                    program=program,
                    additional_count=(
                        serializer
                        .validated_data[
                            "additional_count"
                        ]
                    ),
                )
            )

        except DjangoValidationError as exc:
            detail = (
                exc.message_dict
                if hasattr(
                    exc,
                    "message_dict",
                )
                else {
                    "detail":
                        exc.messages
                }
            )

            raise ValidationError(
                detail
            ) from exc


        return Response(
            preview,
            status=status.HTTP_200_OK,
        )
        
    @action(
        detail=True,
        methods=["post"],
    )
    def extend(
        self,
        request,
        pk=None,
    ):
        program = self.get_object()

        serializer = (
            ProgramExtensionSerializer(
                data=request.data
            )
        )

        serializer.is_valid(
            raise_exception=True
        )

        data = serializer.validated_data


        try:
            result = extend_program(
                program_id=program.id,
                additional_count=(
                    data[
                        "additional_count"
                    ]
                ),
                actor=request.user,
                allow_override=(
                    data[
                        "allow_override"
                    ]
                ),
                override_reason=(
                    data[
                        "override_reason"
                    ]
                ),
            )

        except SessionConflictError as exc:
            return Response(
                {
                    "code":
                        "SESSION_CONFLICT",

                    **exc.preview,
                },
                status=(
                    status.HTTP_409_CONFLICT
                ),
            )

        except DjangoValidationError as exc:
            detail = (
                exc.message_dict
                if hasattr(
                    exc,
                    "message_dict",
                )
                else {
                    "detail":
                        exc.messages
                }
            )

            raise ValidationError(
                detail
            ) from exc


        return Response(
            {
                "program":
                    ProgramSerializer(
                        result["program"],
                        context=(
                            self
                            .get_serializer_context()
                        ),
                    ).data,

                "created_session_count":
                    len(
                        result[
                            "created_sessions"
                        ]
                    ),

                "overridden_session_count":
                    result[
                        "overridden_session_count"
                    ],

                "session_ids": [
                    session.id
                    for session
                    in result[
                        "created_sessions"
                    ]
                ],
            },
            status=(
                status.HTTP_201_CREATED
            ),
        )