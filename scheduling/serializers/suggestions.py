from rest_framework import serializers


class SchedulingSuggestionRequestSerializer(serializers.Serializer):
    days_ahead = serializers.IntegerField(
        min_value=1,
        max_value=90,
        default=30,
        required=False,
    )
    max_results = serializers.IntegerField(
        min_value=1,
        max_value=20,
        default=8,
        required=False,
    )
    interval_minutes = serializers.ChoiceField(
        choices=(15, 30, 60),
        default=30,
        required=False,
    )
    from_datetime = serializers.DateTimeField(
        required=False,
        allow_null=True,
    )


class ProgramScheduleSuggestionRequestSerializer(serializers.Serializer):
    max_results = serializers.IntegerField(
        min_value=1,
        max_value=20,
        default=6,
        required=False,
    )
    interval_minutes = serializers.ChoiceField(
        choices=(15, 30, 60),
        default=30,
        required=False,
    )
