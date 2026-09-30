from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)
from rest_framework import filters, mixins, serializers
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.api import OrganizationScopedQuerysetMixin
from scheduling.models import Session
from scheduling.permissions import SessionPermission
from scheduling.serializers import (
    SessionRescheduleSerializer,
    SessionSerializer,
    MakeupCreateSerializer,
    MakeupPreviewSerializer,
    WaiveMakeupSerializer,
    SchedulingSuggestionRequestSerializer,
)
from scheduling.services import (
    SessionConflictError,
    cancel_session,
    complete_session,
    preview_session_reschedule,
    reschedule_session,
    create_makeup_session,
    preview_makeup_session,
    waive_makeup as waive_makeup_service,
    suggest_session_slots,
)


class SessionViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    organization_lookup = "program__organization_id"

    queryset = (
        Session.objects
        .select_related(
            "program",
            "program__organization",
            "program__service",
            "room",
            "override_by",
            "original_session",
            "disruption",
            "cancelled_by",
        )
        .prefetch_related(
            "instructor_assignments__instructor",
        )
        .order_by("starts_at")
    )

    serializer_class = SessionSerializer

    permission_classes = [
        IsAuthenticated,
        SessionPermission,
    ]

    filter_backends = [
        filters.OrderingFilter,
    ]

    ordering_fields = [
        "starts_at",
        "ends_at",
        "created_at",
    ]

    ordering = ["starts_at"]

    def get_queryset(self):
        queryset = super().get_queryset()
        params = self.request.query_params

        status_value = params.get("status")
        program_id = self._integer_param("program")
        room_id = self._integer_param("room")
        instructor_id = self._integer_param(
            "instructor"
        )

        starts_after = self._datetime_param(
            "starts_after"
        )
        starts_before = self._datetime_param(
            "starts_before"
        )
        
        organization_id = self._integer_param(
            "organization"
        )

        disruption_id = self._integer_param(
            "disruption"
        )

        original_session_id = self._integer_param(
            "original_session"
        )

        makeup_status = params.get(
            "makeup_status"
        )

        session_type = params.get(
            "session_type"
        )

        if status_value:
            valid_statuses = {
                value
                for value, _ in Session.Status.choices
            }

            if status_value not in valid_statuses:
                raise ValidationError({
                    "status": "وضعیت جلسه معتبر نیست."
                })

            queryset = queryset.filter(
                status=status_value,
            )

        if program_id:
            queryset = queryset.filter(
                program_id=program_id,
            )

        if room_id:
            queryset = queryset.filter(
                room_id=room_id,
            )

        if instructor_id:
            queryset = queryset.filter(
                instructor_assignments__instructor_id=(
                    instructor_id
                )
            )

        if starts_after:
            queryset = queryset.filter(
                starts_at__gte=starts_after,
            )

        if starts_before:
            queryset = queryset.filter(
                starts_at__lte=starts_before,
            )
            
        if (
            self.request.user.is_superuser
            and organization_id
        ):
            queryset = queryset.filter(
                program__organization_id=(
                    organization_id
                )
            )


        if disruption_id:
            queryset = queryset.filter(
                disruption_id=disruption_id
            )


        if original_session_id:
            queryset = queryset.filter(
                original_session_id=(
                    original_session_id
                )
            )


        if makeup_status:
            valid_makeup_statuses = {
                value
                for value, _
                in Session.MakeupStatus.choices
            }

            if (
                makeup_status
                not in valid_makeup_statuses
            ):
                raise ValidationError({
                    "makeup_status":
                        "وضعیت جبرانی معتبر نیست."
                })

            queryset = queryset.filter(
                makeup_status=makeup_status
            )


        if session_type:
            valid_session_types = {
                value
                for value, _
                in Session.SessionType.choices
            }

            if (
                session_type
                not in valid_session_types
            ):
                raise ValidationError({
                    "session_type":
                        "نوع جلسه معتبر نیست."
                })

            queryset = queryset.filter(
                session_type=session_type
            )

        return queryset.distinct()

    def _integer_param(self, name):
        value = self.request.query_params.get(name)

        if not value:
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

    def _datetime_param(self, name):
        value = self.request.query_params.get(name)

        if not value:
            return None

        field = serializers.DateTimeField()

        try:
            return field.run_validation(value)
        except serializers.ValidationError as exc:
            raise ValidationError({
                name: exc.detail,
            }) from exc

    def _schedule_data(self, request, session):
        serializer = SessionRescheduleSerializer(
            data=request.data,
            context={"session": session},
        )
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        return serializer, {
            "room": data.get("room", session.room),
            "starts_at": data.get(
                "starts_at",
                session.starts_at,
            ),
            "ends_at": data.get(
                "ends_at",
                session.ends_at,
            ),
        }

    @action(
        detail=True,
        methods=["post"],
        url_path="preview-reschedule",
    )
    def preview_reschedule(self, request, pk=None):
        session = self.get_object()
        _, schedule = self._schedule_data(
            request,
            session,
        )

        try:
            preview = preview_session_reschedule(
                session=session,
                **schedule,
            )
        except DjangoValidationError as exc:
            raise ValidationError(
                exc.message_dict
            ) from exc

        return Response(preview)

    @action(detail=True, methods=["post"])
    def reschedule(self, request, pk=None):
        session = self.get_object()
        input_serializer, schedule = (
            self._schedule_data(request, session)
        )

        data = input_serializer.validated_data

        try:
            updated_session = reschedule_session(
                session_id=session.id,
                room_id=schedule["room"].id,
                starts_at=schedule["starts_at"],
                ends_at=schedule["ends_at"],
                actor=request.user,
                allow_override=data["allow_override"],
                override_reason=data["override_reason"],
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
            raise ValidationError(
                exc.message_dict
            ) from exc

        return Response(
            SessionSerializer(
                updated_session,
                context=self.get_serializer_context(),
            ).data,
        )

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        session = self.get_object()

        try:
            session = cancel_session(
                session_id=session.id
            )
        except DjangoValidationError as exc:
            raise ValidationError(
                exc.message_dict
            ) from exc

        return Response(
            self.get_serializer(session).data
        )

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        session = self.get_object()

        try:
            session = complete_session(
                session_id=session.id
            )
        except DjangoValidationError as exc:
            raise ValidationError(
                exc.message_dict
            ) from exc

        return Response(
            self.get_serializer(session).data
        )
        
    @action(
        detail=True,
        methods=["post"],
        url_path="preview-makeup",
    )
    def preview_makeup(
        self,
        request,
        pk=None,
    ):
        session = self.get_object()

        serializer = (
            MakeupPreviewSerializer(
                data=request.data
            )
        )

        serializer.is_valid(
            raise_exception=True
        )

        data = serializer.validated_data

        try:
            preview = (
                preview_makeup_session(
                    original_session=session,
                    room=data["room"],
                    starts_at=(
                        data["starts_at"]
                    ),
                    ends_at=(
                        data["ends_at"]
                    ),
                )
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                exc.message_dict
            ) from exc

        return Response(preview)
    
    @action(
        detail=True,
        methods=["post"],
        url_path="create-makeup",
    )
    def create_makeup(
        self,
        request,
        pk=None,
    ):
        session = self.get_object()

        serializer = (
            MakeupCreateSerializer(
                data=request.data
            )
        )

        serializer.is_valid(
            raise_exception=True
        )

        data = serializer.validated_data

        try:
            makeup = create_makeup_session(
                original_session_id=(
                    session.id
                ),
                room_id=(
                    data["room"].id
                ),
                starts_at=(
                    data["starts_at"]
                ),
                ends_at=(
                    data["ends_at"]
                ),
                actor=request.user,
                allow_override=(
                    data["allow_override"]
                ),
                override_reason=(
                    data["override_reason"]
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
            raise ValidationError(
                exc.message_dict
            ) from exc


        return Response(
            SessionSerializer(
                makeup,
                context=(
                    self.get_serializer_context()
                ),
            ).data,
            status=(
                status.HTTP_201_CREATED
            ),
        )
        

    @action(
        detail=True,
        methods=["post"],
        url_path="suggest-reschedule",
    )
    def suggest_reschedule(self, request, pk=None):
        session = self.get_object()
        serializer = SchedulingSuggestionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            suggestions = suggest_session_slots(
                session=session,
                for_makeup=False,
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
            "session_id": session.id,
            "suggestions": suggestions,
        })

    @action(
        detail=True,
        methods=["post"],
        url_path="suggest-makeup",
    )
    def suggest_makeup(self, request, pk=None):
        session = self.get_object()
        serializer = SchedulingSuggestionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            suggestions = suggest_session_slots(
                session=session,
                for_makeup=True,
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
            "session_id": session.id,
            "suggestions": suggestions,
        })

    @action(
        detail=True,
        methods=["post"],
        url_path="waive-makeup",
    )
    def waive_makeup(
        self,
        request,
        pk=None,
    ):
        session = self.get_object()

        serializer = (
            WaiveMakeupSerializer(
                data=request.data
            )
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            session = waive_makeup_service(
                session_id=session.id,
                actor=request.user,
                reason=(
                    serializer
                    .validated_data[
                        "reason"
                    ]
                ),
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                exc.message_dict
            ) from exc


        return Response(
            SessionSerializer(
                session,
                context=(
                    self.get_serializer_context()
                ),
            ).data
        )