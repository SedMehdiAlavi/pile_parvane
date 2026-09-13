from rest_framework import serializers

from crm.models import Payment
from scheduling.models import Program


class ConfirmPaymentSerializer(
    serializers.Serializer
):
    amount = serializers.DecimalField(
        max_digits=14,
        decimal_places=0,
        min_value=0,
    )

    payment_date = serializers.DateField()

    method = serializers.ChoiceField(
        choices=Payment.Method.choices,
        default=Payment.Method.CARD_TO_CARD,
    )

    note = serializers.CharField(
        required=False,
        allow_blank=True,
    )


class ConfirmRegistrationSerializer(
    serializers.Serializer
):
    program_id = serializers.PrimaryKeyRelatedField(
        source="program",
        queryset=Program.objects.all(),
    )


class RejectRegistrationSerializer(
    serializers.Serializer
):
    reason = serializers.CharField(
        max_length=1000,
    )