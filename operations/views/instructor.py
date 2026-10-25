from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404
from rest_framework import filters, mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User
from operations.models import (
    Instructor,
    OrganizationInstructor,
)
from operations.permissions import InstructorPermission
from operations.serializers import (
    InstructorCreateSerializer,
    InstructorSerializer,
    OrganizationInstructorSerializer,
)
from organizations.models import Organization


class InstructorViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = InstructorSerializer
    permission_classes = [
        IsAuthenticated,
        InstructorPermission,
    ]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    search_fields = [
        "full_name",
        "mobile",
    ]
    ordering_fields = [
        "id",
        "full_name",
        "created_at",
    ]
    ordering = ["id"]

    def get_serializer_class(self):
        if self.action == "create":
            return InstructorCreateSerializer

        return InstructorSerializer

    def get_queryset(self):
        user = self.request.user
        params = self.request.query_params

        queryset = Instructor.objects.all()
        organization_id = None

        if user.is_superuser:
            organization_id = params.get("organization")

            if organization_id:
                queryset = queryset.filter(
                    Q(organization_memberships__organization_id=organization_id)
                    | Q(external_organization_id=organization_id)
                )
        else:
            organization_id = user.organization_id

            queryset = queryset.filter(
                Q(organization_memberships__organization_id=organization_id)
                | Q(external_organization_id=organization_id)
            )

        is_active = params.get("is_active")
        membership_active = params.get("membership_active")

        if is_active in {"true", "1"}:
            queryset = queryset.filter(is_active=True)
        elif is_active in {"false", "0"}:
            queryset = queryset.filter(is_active=False)

        if organization_id:
            membership_queryset = (
                OrganizationInstructor.objects
                .select_related("organization")
                .filter(organization_id=organization_id)
            )

            if membership_active in {"true", "1"}:
                queryset = queryset.filter(
                    Q(organization_memberships__organization_id=organization_id,
                      organization_memberships__is_active=True)
                    | Q(external_organization_id=organization_id)
                )
                membership_queryset = (
                    membership_queryset.filter(is_active=True)
                )

            elif membership_active in {"false", "0"}:
                queryset = queryset.filter(
                    organization_memberships__organization_id=organization_id,
                    organization_memberships__is_active=False,
                )
                membership_queryset = (
                    membership_queryset.filter(is_active=False)
                )

            queryset = queryset.prefetch_related(
                Prefetch(
                    "organization_memberships",
                    queryset=membership_queryset,
                    to_attr="selected_memberships",
                )
            )

        return queryset.distinct().order_by("id")

    @action(detail=False, methods=["get"], url_path="eligible-users")
    def eligible_users(self, request):
        organization_id = (
            request.query_params.get("organization") if request.user.is_superuser
            else request.user.organization_id
        )
        if not organization_id:
            raise ValidationError({"organization": "مجموعه را انتخاب کنید."})
        users = User.objects.filter(
            organization_id=organization_id, is_active=True, is_superuser=False,
            instructor_profile__isnull=True,
        ).order_by("first_name", "last_name", "username")
        return Response([
            {"id": user.id, "name": user.get_full_name().strip() or user.username,
             "username": user.username, "mobile": user.mobile}
            for user in users
        ])

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(
            data=request.data,
        )
        serializer.is_valid(raise_exception=True)

        instructor = serializer.save()
        output = InstructorSerializer(
            instructor,
            context={
                **self.get_serializer_context(),
                "organization": serializer.validated_data.get("organization"),
            },
        )

        return Response(
            output.data,
            status=status.HTTP_201_CREATED,
        )

    def _get_target_organization(self, request):
        if not request.user.is_superuser:
            return request.user.organization

        organization_id = request.data.get(
            "organization_id"
        )

        if not organization_id:
            raise ValidationError({
                "organization_id": (
                    "انتخاب مجموعه الزامی است."
                )
            })

        return get_object_or_404(
            Organization,
            id=organization_id,
        )

    @action(
        detail=True,
        methods=["post"],
        url_path="activate-membership",
    )
    def activate_membership(self, request, pk=None):
        instructor = self.get_object()
        organization = self._get_target_organization(
            request
        )

        if instructor.external_organization_id is not None:
            raise ValidationError({"instructor": "مربی خارجی عضویت رسمی ندارد."})
        membership = get_object_or_404(
            OrganizationInstructor,
            organization=organization,
            instructor=instructor,
        )

        if not membership.is_active:
            membership.is_active = True
            membership.save(
                update_fields=["is_active", "updated_at"],
            )

        return Response(
            OrganizationInstructorSerializer(
                membership
            ).data,
            status=status.HTTP_200_OK,
        )

    @action(
        detail=True,
        methods=["post"],
        url_path="deactivate-membership",
    )
    def deactivate_membership(self, request, pk=None):
        instructor = self.get_object()
        organization = self._get_target_organization(
            request
        )

        if instructor.external_organization_id is not None:
            raise ValidationError({"instructor": "مربی خارجی عضویت رسمی ندارد."})
        membership = get_object_or_404(
            OrganizationInstructor,
            organization=organization,
            instructor=instructor,
        )

        if membership.is_active:
            membership.is_active = False
            membership.save(
                update_fields=["is_active", "updated_at"],
            )

        return Response(
            OrganizationInstructorSerializer(
                membership
            ).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        instructor = self.get_object()

        if not instructor.is_active:
            instructor.is_active = True
            instructor.save(
                update_fields=["is_active", "updated_at"],
            )

        return Response(
            InstructorSerializer(
                instructor,
                context=self.get_serializer_context(),
            ).data,
        )

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        instructor = self.get_object()

        if instructor.is_active:
            instructor.is_active = False
            instructor.save(
                update_fields=["is_active", "updated_at"],
            )

        return Response(
            InstructorSerializer(
                instructor,
                context=self.get_serializer_context(),
            ).data,
        )