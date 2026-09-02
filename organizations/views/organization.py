from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from organizations.models import Organization
from organizations.permissions import OrganizationPermission
from organizations.serializers import OrganizationSerializer


class OrganizationViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = OrganizationSerializer
    permission_classes = [
        IsAuthenticated,
        OrganizationPermission,
    ]

    def get_queryset(self):
        user = self.request.user
        queryset = Organization.objects.all()

        if user.is_superuser:
            return queryset

        if user.organization_id is None:
            return queryset.none()

        return queryset.filter(id=user.organization_id)

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        organization = self.get_object()

        if organization.is_active:
            return Response(
                self.get_serializer(organization).data,
                status=status.HTTP_200_OK,
            )

        organization.is_active = True
        organization.save(
            update_fields=["is_active", "updated_at"],
        )

        return Response(
            self.get_serializer(organization).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        organization = self.get_object()

        if not organization.is_active:
            return Response(
                self.get_serializer(organization).data,
                status=status.HTTP_200_OK,
            )

        organization.is_active = False
        organization.save(
            update_fields=["is_active", "updated_at"],
        )

        return Response(
            self.get_serializer(organization).data,
            status=status.HTTP_200_OK,
        )