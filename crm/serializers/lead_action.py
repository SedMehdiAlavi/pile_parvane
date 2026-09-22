from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from crm.models import LeadAction


class LeadActionSerializer(serializers.ModelSerializer):
    actor = UserSummarySerializer(read_only=True)
    action_type_display = serializers.CharField(
        source="get_action_type_display",
        read_only=True,
    )
    follow_up_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = LeadAction
        fields = (
            "id",
            "action_type",
            "action_type_display",
            "description",
            "result",
            "next_action",
            "actor",
            "follow_up_id",
            "metadata",
            "created_at",
        )


class LeadActionCreateSerializer(serializers.Serializer):
    description = serializers.CharField(max_length=2000)
    result = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=250,
    )
    next_action = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=250,
    )
