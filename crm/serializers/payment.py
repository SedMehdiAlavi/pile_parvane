from rest_framework import serializers

from accounts.serializers import (
    UserSummarySerializer,
)
from crm.models import Payment


class PaymentSerializer(
    serializers.ModelSerializer
):
    created_by = UserSummarySerializer(
        read_only=True,
    )

    method_display = serializers.CharField(
        source="get_method_display",
        read_only=True,
    )

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    class Meta:
        model = Payment

        fields = (
            "id",
            "registration_id",
            "amount",
            "date",
            "method",
            "method_display",
            "status",
            "status_display",
            "receipt",
            "note",
            "created_by",
            "created_at",
        )

        read_only_fields = fields