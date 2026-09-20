from rest_framework.exceptions import (
    ValidationError,
)
from rest_framework.permissions import (
    IsAuthenticated,
)
from rest_framework.response import Response
from rest_framework.views import APIView

from organizations.models import (
    Organization,
)
from reports.permissions import (
    ReportsPermission,
)
from reports.services import (
    build_reports_dashboard,
)


def _organization_for_request(
    request,
):
    user = request.user

    if user.is_superuser:
        organization_id = (
            request.query_params.get(
                "organization"
            )
        )

        if not organization_id:
            raise ValidationError({
                "organization":
                    "انتخاب مجموعه الزامی است."
            })

        try:
            return (
                Organization.objects.get(
                    pk=organization_id,
                    is_active=True,
                )
            )

        except Organization.DoesNotExist as exc:
            raise ValidationError({
                "organization":
                    "مجموعه معتبر نیست."
            }) from exc

    return user.organization


class ReportsDashboardAPIView(
    APIView
):
    permission_classes = [
        IsAuthenticated,
        ReportsPermission,
    ]

    def get(
        self,
        request,
    ):
        organization = (
            _organization_for_request(
                request
            )
        )

        return Response(
            build_reports_dashboard(
                organization
            )
        )
