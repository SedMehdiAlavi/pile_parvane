from rest_framework import serializers

from scheduling.models import Program


class ProgramSummarySerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    class Meta:
        model = Program
        fields = (
            "id",
            "title",
            "schedule_type",
            "status",
            "status_display",
        )