from django.db import transaction
from django.utils import timezone
from rest_framework import (
    mixins,
    status,
    viewsets,
)
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from core.api import (
    OrganizationScopedQuerysetMixin,
)
from operations.models import ProgramType
from operations.permissions import (
    ProgramTypePermission,
)
from operations.serializers import (
    ProgramTypeReorderSerializer,
    ProgramTypeSerializer,
)


class ProgramTypeViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = (
        ProgramType.objects
        .select_related(
            "organization",
            "created_by",
        )
        .order_by(
            "sort_order",
            "id",
        )
    )

    serializer_class = (
        ProgramTypeSerializer
    )

    permission_classes = [
        IsAuthenticated,
        ProgramTypePermission,
    ]

    def get_queryset(self):
        queryset = super().get_queryset()

        params = self.request.query_params

        if (
            self.request.user.is_superuser
            and params.get("organization")
        ):
            queryset = queryset.filter(
                organization_id=params[
                    "organization"
                ]
            )

        active = params.get(
            "is_active"
        )

        if active == "true":
            queryset = queryset.filter(
                is_active=True
            )

        elif active == "false":
            queryset = queryset.filter(
                is_active=False
            )

        return queryset

    def destroy(
        self,
        request,
        *args,
        **kwargs,
    ):
        instance = self.get_object()

        in_use = (
            instance.services.exists()
            or instance.programs.exists()
        )

        if in_use:
            instance.is_active = False

            instance.archived_at = (
                timezone.now()
            )

            instance.save(
                update_fields=[
                    "is_active",
                    "archived_at",
                    "updated_at",
                ]
            )

            return Response({
                "deleted": False,
                "archived": True,
                "message": (
                    "این نوع در سوابق استفاده شده است؛ "
                    "به‌جای حذف بایگانی شد."
                ),
            })

        instance.delete()

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )

    @action(
        detail=False,
        methods=["post"],
    )
    @transaction.atomic
    def reorder(
        self,
        request,
    ):
        serializer = (
            ProgramTypeReorderSerializer(
                data=request.data
            )
        )

        serializer.is_valid(
            raise_exception=True
        )

        data = serializer.validated_data

        user = request.user

        if user.is_superuser:
            organization_id = data.get(
                "organization_id"
            )

            if not organization_id:
                raise ValidationError({
                    "organization_id":
                        "انتخاب مجموعه الزامی است."
                })

        else:
            organization_id = (
                user.organization_id
            )


        rows = list(
            ProgramType.objects
            .select_for_update()
            .filter(
                organization_id=(
                    organization_id
                )
            )
            .order_by(
                "sort_order",
                "id",
            )
        )


        ordered_ids = data[
            "ordered_ids"
        ]


        current_ids = {
            row.id
            for row in rows
        }

        supplied_ids = set(
            ordered_ids
        )


        if (
            current_ids
            != supplied_ids
            or len(ordered_ids)
            != len(supplied_ids)
        ):
            raise ValidationError({
                "ordered_ids":
                    "فهرست نوع‌ها کامل یا معتبر نیست."
            })


        by_id = {
            row.id: row
            for row in rows
        }


        for index, row_id in enumerate(
            ordered_ids
        ):
            row = by_id[row_id]

            row.sort_order = index


        ProgramType.objects.bulk_update(
            rows,
            [
                "sort_order",
                "updated_at",
            ],
        )


        return Response({
            "ordered_ids":
                ordered_ids,
        })