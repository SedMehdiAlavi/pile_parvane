from rest_framework import (
    filters,
    mixins,
    status,
    viewsets,
)
from rest_framework.decorators import action
from rest_framework.parsers import (
    FormParser,
    MultiPartParser,
)
from rest_framework.permissions import (
    IsAuthenticated,
)
from rest_framework.response import Response

from core.api import (
    OrganizationScopedQuerysetMixin,
)
from crm.models import Registration
from crm.permissions import (
    RegistrationPermission,
)
from crm.serializers import (
    RegistrationReceiptSerializer,
    RegistrationSerializer,
    ConfirmPaymentSerializer,
    ConfirmRegistrationSerializer,
    PaymentSerializer,
    RejectRegistrationSerializer,
)

from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)

from rest_framework.exceptions import ValidationError

from crm.services.registration import (
    confirm_payment,
    confirm_registration,
    reject_registration,
)


class RegistrationViewSet(
    OrganizationScopedQuerysetMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = (
        Registration.objects
        .select_related(
            "organization",
            "lead",
            "parent",
            "child",
            "service",
            "program",
            "created_by",
        )
        .order_by("-created_at")
    )

    serializer_class = RegistrationSerializer

    permission_classes = [
        IsAuthenticated,
        RegistrationPermission,
    ]

    filter_backends = [
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    search_fields = [
        "code",
        "parent__name",
        "parent__phone",
        "child__name",
        "note",
    ]

    ordering_fields = [
        "id",
        "code",
        "status",
        "payment_status",
        "payment_date",
        "created_at",
    ]

    def get_serializer_class(self):
        if self.action == "upload_receipt":
            return RegistrationReceiptSerializer

        if self.action == "confirm_payment_action":
            return ConfirmPaymentSerializer

        if self.action == "confirm_registration_action":
            return ConfirmRegistrationSerializer

        if self.action == "reject_registration_action":
            return RejectRegistrationSerializer

        return RegistrationSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        params = self.request.query_params

        for field in (
            "parent",
            "child",
            "service",
            "program",
            "lead",
        ):
            value = params.get(field)

            if value:
                queryset = queryset.filter(
                    **{
                        f"{field}_id": value,
                    }
                )

        status_value = params.get("status")

        if status_value:
            queryset = queryset.filter(
                status=status_value
            )

        payment_status = params.get(
            "payment_status"
        )

        if payment_status:
            queryset = queryset.filter(
                payment_status=payment_status
            )

        return queryset

    @action(
        detail=True,
        methods=["post"],
        url_path="upload-receipt",
        parser_classes=[
            MultiPartParser,
            FormParser,
        ],
    )
    def upload_receipt(
        self,
        request,
        pk=None,
    ):
        registration = self.get_object()

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        registration.receipt = (
            serializer.validated_data[
                "receipt"
            ]
        )

        registration.payment_status = (
            Registration.PaymentStatus
            .RECEIPT_RECEIVED
        )

        if "amount" in serializer.validated_data:
            registration.amount = (
                serializer.validated_data[
                    "amount"
                ]
            )

        if (
            "payment_date"
            in serializer.validated_data
        ):
            registration.payment_date = (
                serializer.validated_data[
                    "payment_date"
                ]
            )

        registration.full_clean()
        registration.save()

        return Response(
            RegistrationSerializer(
                registration,
                context=self.get_serializer_context(),
            ).data,
            status=status.HTTP_200_OK,
        )
        
    @action(
        detail=True,
        methods=["post"],
        url_path="confirm-payment",
    )
    def confirm_payment_action(
        self,
        request,
        pk=None,
    ):
        registration = self.get_object()

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            payment, created = confirm_payment(
                registration_id=registration.id,
                actor=request.user,
                **serializer.validated_data,
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                exc.message_dict
                if hasattr(exc, "message_dict")
                else exc.messages
            ) from exc


        return Response(
            {
                "created": created,
                "payment": PaymentSerializer(
                    payment,
                    context=(
                        self.get_serializer_context()
                    ),
                ).data,
            },
            status=(
                status.HTTP_201_CREATED
                if created
                else status.HTTP_200_OK
            ),
        )


    @action(
        detail=True,
        methods=["post"],
        url_path="confirm",
    )
    def confirm_registration_action(
        self,
        request,
        pk=None,
    ):
        registration = self.get_object()

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            registration, created = (
                confirm_registration(
                    registration_id=registration.id,
                    program=(
                        serializer.validated_data[
                            "program"
                        ]
                    ),
                    actor=request.user,
                )
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                exc.message_dict
                if hasattr(exc, "message_dict")
                else exc.messages
            ) from exc


        return Response(
            {
                "created": created,
                "registration":
                    RegistrationSerializer(
                        registration,
                        context=(
                            self.get_serializer_context()
                        ),
                    ).data,
            },
            status=status.HTTP_200_OK,
        )


    @action(
        detail=True,
        methods=["post"],
        url_path="reject",
    )
    def reject_registration_action(
        self,
        request,
        pk=None,
    ):
        registration = self.get_object()

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            registration = reject_registration(
                registration_id=registration.id,
                reason=(
                    serializer.validated_data[
                        "reason"
                    ]
                ),
            )

        except DjangoValidationError as exc:
            raise ValidationError(
                exc.message_dict
                if hasattr(exc, "message_dict")
                else exc.messages
            ) from exc


        return Response(
            RegistrationSerializer(
                registration,
                context=self.get_serializer_context(),
            ).data,
        )