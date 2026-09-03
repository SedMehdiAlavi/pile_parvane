from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)
from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from scheduling.models import Session, SessionInstructor
from scheduling.permissions import (
    SessionInstructorPermission,
)
from scheduling.serializers import (
    SessionInstructorCreateSerializer,
    SessionInstructorReplaceSerializer,
    SessionInstructorSerializer,
    SessionInstructorUpdateSerializer,
)
from scheduling.services import (
    SessionConflictError,
    add_session_instructor,
    remove_session_instructor,
    replace_session_instructor,
    update_session_instructor,
)


class SessionInstructorViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [
        IsAuthenticated,
        SessionInstructorPermission,
    ]

    def get_session(self):
        if not hasattr(self, "_session"):
            queryset = (
                Session.objects
                .select_related(
                    "program",
                    "program__organization",
                    "room",
                )
            )

            if not self.request.user.is_superuser:
                queryset = queryset.filter(
                    program__organization_id=(
                        self.request.user.organization_id
                    )
                )

            self._session = get_object_or_404(
                queryset,
                pk=self.kwargs["session_pk"],
            )

        return self._session

    def get_queryset(self):
        return (
            SessionInstructor.objects
            .select_related(
                "session",
                "session__program",
                "session__program__organization",
                "instructor",
                "assigned_by",
            )
            .filter(session=self.get_session())
            .order_by("assigned_at")
        )

    def get_serializer_class(self):
        serializer_map = {
            "create": SessionInstructorCreateSerializer,
            "update": SessionInstructorUpdateSerializer,
            "partial_update": (
                SessionInstructorUpdateSerializer
            ),
            "replace": (
                SessionInstructorReplaceSerializer
            ),
        }

        return serializer_map.get(
            self.action,
            SessionInstructorSerializer,
        )

    def _raise_validation_error(self, exc):
        detail = (
            exc.message_dict
            if hasattr(exc, "message_dict")
            else {"detail": exc.messages}
        )
        raise ValidationError(detail) from exc

    def create(self, request, *args, **kwargs):
        session = self.get_session()
        serializer = self.get_serializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            assignment = add_session_instructor(
                session_id=session.id,
                instructor_id=data["instructor"].id,
                role=data["role"],
                notes=data["notes"],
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
            self._raise_validation_error(exc)

        return Response(
            SessionInstructorSerializer(
                assignment
            ).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        assignment = self.get_object()

        serializer = self.get_serializer(
            data=request.data,
            partial=kwargs.get("partial", False),
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            assignment = update_session_instructor(
                session_id=self.get_session().id,
                assignment_id=assignment.id,
                role=data.get("role"),
                notes=data.get("notes"),
            )
        except DjangoValidationError as exc:
            self._raise_validation_error(exc)

        return Response(
            SessionInstructorSerializer(
                assignment
            ).data
        )

    def partial_update(
        self,
        request,
        *args,
        **kwargs,
    ):
        kwargs["partial"] = True
        return self.update(
            request,
            *args,
            **kwargs,
        )

    def destroy(self, request, *args, **kwargs):
        assignment = self.get_object()

        try:
            remove_session_instructor(
                session_id=self.get_session().id,
                assignment_id=assignment.id,
            )
        except DjangoValidationError as exc:
            self._raise_validation_error(exc)

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )

    def replace(self, request, *args, **kwargs):
        assignment = self.get_object()

        serializer = self.get_serializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            assignment = replace_session_instructor(
                session_id=self.get_session().id,
                assignment_id=assignment.id,
                new_instructor_id=(
                    data["new_instructor"].id
                ),
                actor=request.user,
                notes=data.get("notes"),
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
            self._raise_validation_error(exc)

        return Response(
            SessionInstructorSerializer(
                assignment
            ).data
        )