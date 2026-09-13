from rest_framework import serializers

from crm.models import Child, Lead, Parent


class ParentSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Parent
        fields = (
            "id",
            "name",
            "phone",
        )


class ChildSummarySerializer(serializers.ModelSerializer):
    gender_display = serializers.CharField(
        source="get_gender_display",
        read_only=True,
    )

    class Meta:
        model = Child
        fields = (
            "id",
            "name",
            "birth_date",
            "gender",
            "gender_display",
        )


class LeadSummarySerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    class Meta:
        model = Lead
        fields = (
            "id",
            "full_name",
            "mobile",
            "status",
            "status_display",
        )