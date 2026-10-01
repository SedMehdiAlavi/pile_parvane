from rest_framework import serializers

from scheduling.models import OfficialHoliday


class OfficialHolidaySerializer(serializers.ModelSerializer):
    class Meta:
        model = OfficialHoliday
        fields = (
            "id",
            "date",
            "jalali_year",
            "title",
            "source_url",
        )
        read_only_fields = fields
