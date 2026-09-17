from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)
from rest_framework import (
    filters,
    generics,
    status,
)
from rest_framework.exceptions import (
    ValidationError,
)
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticated,
)
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import (
    AccessRequest,
)
from accounts.permissions import (
    AccessRequestPermission,
)
from accounts.serializers import (
    AccessRequestAdminSerializer,
    AccessRequestCreateSerializer,
    AccessRequestPublicSerializer,
    ApproveAccessRequestSerializer,
    RejectAccessRequestSerializer,
    VerifyAccessRequestEmailSerializer,
)
from accounts.services import (
    approve_access_request,
    reject_access_request,
    send_access_request_otp,
    verify_access_request_email,
)


def _validation_detail(exc):
    if hasattr(
        exc,
        "message_dict",
    ):
        return exc.message_dict

    return {
        "detail":
            exc.messages
    }


class AccessRequestListCreateAPIView(
    generics.ListCreateAPIView
):
    required_permission = (
        "accounts.view_accessrequest"
    )

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "name",
        "username",
        "email",
        "mobile",
    ]

    ordering_fields = [
        "created_at",
        "reviewed_at",
        "status",
    ]

    ordering = [
        "-created_at",
    ]

    def get_permissions(self):
        if (
            self.request.method
            == "POST"
        ):
            return [
                AllowAny()
            ]

        return [
            IsAuthenticated(),
            AccessRequestPermission(),
        ]

    def get_serializer_class(self):
        if (
            self.request.method
            == "POST"
        ):
            return (
                AccessRequestCreateSerializer
            )

        return (
            AccessRequestAdminSerializer
        )

    def get_queryset(self):
        user = self.request.user

        queryset = (
            AccessRequest.objects
            .select_related(
                "organization",
                "reviewed_by",
                "approved_user",
            )
            .order_by(
                "-created_at"
            )
        )

        if not user.is_authenticated:
            return queryset.none()

        if user.is_superuser:
            organization_id = (
                self.request
                .query_params
                .get(
                    "organization"
                )
            )

            if organization_id:
                queryset = (
                    queryset.filter(
                        organization_id=(
                            organization_id
                        )
                    )
                )

        else:
            queryset = (
                queryset.filter(
                    organization_id=(
                        user.organization_id
                    )
                )
            )

        request_status = (
            self.request
            .query_params
            .get(
                "status"
            )
        )

        if request_status:
            queryset = (
                queryset.filter(
                    status=request_status
                )
            )

        return queryset

    def create(
        self,
        request,
        *args,
        **kwargs,
    ):
        serializer = (
            AccessRequestCreateSerializer(
                data=request.data
            )
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            access_request = (
                serializer.save()
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                _validation_detail(exc)
            ) from exc

        email_warning = None

        try:
            access_request = (
                send_access_request_otp(
                    access_request_id=(
                        access_request.id
                    ),
                )
            )

        except DjangoValidationError as exc:
            email_warning = (
                _validation_detail(
                    exc
                )
            )

            access_request.refresh_from_db()

        data = (
            AccessRequestPublicSerializer(
                access_request
            ).data
        )

        if email_warning:
            data["email_sent"] = False
            data["email_warning"] = (
                email_warning
            )

        else:
            data["email_sent"] = True

        return Response(
            data,
            status=(
                status.HTTP_201_CREATED
            ),
        )


class VerifyAccessRequestEmailAPIView(
    APIView
):
    permission_classes = [
        AllowAny,
    ]

    def post(
        self,
        request,
        public_id,
    ):
        serializer = (
            VerifyAccessRequestEmailSerializer(
                data=request.data
            )
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            access_request = (
                verify_access_request_email(
                    public_id=public_id,
                    code=(
                        serializer
                        .validated_data[
                            "code"
                        ]
                    ),
                )
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                _validation_detail(exc)
            ) from exc

        return Response(
            AccessRequestPublicSerializer(
                access_request
            ).data
        )


class ResendAccessRequestCodeAPIView(
    APIView
):
    permission_classes = [
        AllowAny,
    ]

    def post(
        self,
        request,
        public_id,
    ):
        try:
            access_request = (
                AccessRequest.objects.get(
                    public_id=public_id
                )
            )

        except AccessRequest.DoesNotExist:
            raise ValidationError({
                "detail":
                    "درخواست پیدا نشد."
            })

        try:
            access_request = (
                send_access_request_otp(
                    access_request_id=(
                        access_request.id
                    ),
                )
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                _validation_detail(exc)
            ) from exc

        return Response(
            AccessRequestPublicSerializer(
                access_request
            ).data
        )


class AccessRequestDetailAPIView(
    generics.RetrieveAPIView
):
    serializer_class = (
        AccessRequestAdminSerializer
    )

    permission_classes = [
        IsAuthenticated,
        AccessRequestPermission,
    ]

    required_permission = (
        "accounts.view_accessrequest"
    )

    def get_queryset(self):
        user = self.request.user

        queryset = (
            AccessRequest.objects
            .select_related(
                "organization",
                "reviewed_by",
                "approved_user",
            )
        )

        if user.is_superuser:
            return queryset

        return queryset.filter(
            organization_id=(
                user.organization_id
            )
        )


class ApproveAccessRequestAPIView(
    APIView
):
    permission_classes = [
        IsAuthenticated,
        AccessRequestPermission,
    ]

    required_permission = (
        "accounts.change_accessrequest"
    )

    def post(
        self,
        request,
        pk,
    ):
        serializer = (
            ApproveAccessRequestSerializer(
                data=request.data
            )
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            approve_access_request(
                access_request_id=pk,
                actor=request.user,
                role_name=(
                    serializer
                    .validated_data[
                        "role"
                    ]
                ),
                review_note=(
                    serializer
                    .validated_data[
                        "review_note"
                    ]
                ),
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                _validation_detail(exc)
            ) from exc

        access_request = (
            AccessRequest.objects
            .select_related(
                "organization",
                "reviewed_by",
                "approved_user",
            )
            .get(pk=pk)
        )

        return Response(
            AccessRequestAdminSerializer(
                access_request
            ).data
        )


class RejectAccessRequestAPIView(
    APIView
):
    permission_classes = [
        IsAuthenticated,
        AccessRequestPermission,
    ]

    required_permission = (
        "accounts.change_accessrequest"
    )

    def post(
        self,
        request,
        pk,
    ):
        serializer = (
            RejectAccessRequestSerializer(
                data=request.data
            )
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            access_request = (
                reject_access_request(
                    access_request_id=pk,
                    actor=request.user,
                    review_note=(
                        serializer
                        .validated_data[
                            "review_note"
                        ]
                    ),
                )
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                _validation_detail(exc)
            ) from exc

        return Response(
            AccessRequestAdminSerializer(
                access_request
            ).data
        )