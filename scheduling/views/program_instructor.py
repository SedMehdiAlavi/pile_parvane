from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from scheduling.models import (
    Program,
    ProgramInstructor,
)
from scheduling.permissions import (
    ProgramInstructorPermission,
)
from scheduling.serializers import (
    ProgramInstructorSerializer,
)


class ProgramInstructorViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ProgramInstructorSerializer

    permission_classes = [
        IsAuthenticated,
        ProgramInstructorPermission,
    ]

    def get_program(self):
        if not hasattr(self, "_program"):
            queryset = Program.objects.select_related(
                "organization"
            )

            if not self.request.user.is_superuser:
                queryset = queryset.filter(
                    organization_id=(
                        self.request.user.organization_id
                    )
                )

            self._program = get_object_or_404(
                queryset,
                pk=self.kwargs["program_pk"],
            )

        return self._program

    def get_queryset(self):
        return (
            ProgramInstructor.objects
            .select_related(
                "program",
                "program__organization",
                "instructor",
                "assigned_by",
            )
            .filter(program=self.get_program())
            .order_by("assigned_at")
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["program"] = self.get_program()
        return context

    def _ensure_program_is_editable(self):
        program = self.get_program()

        if program.status != Program.Status.DRAFT:
            raise ValidationError({
                "program": (
                    "مربی‌های برنامه فقط در وضعیت "
                    "پیش‌نویس قابل تغییر هستند."
                )
            })

    def create(self, request, *args, **kwargs):
        self._ensure_program_is_editable()

        return super().create(
            request,
            *args,
            **kwargs,
        )

    def update(self, request, *args, **kwargs):
        self._ensure_program_is_editable()

        return super().update(
            request,
            *args,
            **kwargs,
        )

    def destroy(self, request, *args, **kwargs):
        self._ensure_program_is_editable()

        return super().destroy(
            request,
            *args,
            **kwargs,
        )