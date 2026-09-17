from rest_framework import serializers


class ProgramExtensionSerializer(
    serializers.Serializer
):
    additional_count = (
        serializers.IntegerField(
            min_value=1,
            max_value=60,
            default=1,
        )
    )

    allow_override = (
        serializers.BooleanField(
            default=False,
        )
    )

    override_reason = (
        serializers.CharField(
            required=False,
            allow_blank=True,
            default="",
        )
    )

    def validate(self, attrs):
        if (
            attrs["allow_override"]
            and not attrs[
                "override_reason"
            ].strip()
        ):
            raise serializers.ValidationError({
                "override_reason":
                    "در حالت Override ثبت دلیل الزامی است."
            })

        return attrs