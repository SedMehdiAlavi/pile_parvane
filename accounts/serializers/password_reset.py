from rest_framework import serializers


class PasswordResetRequestSerializer(
    serializers.Serializer
):
    email = serializers.EmailField()


class PasswordResetVerifySerializer(
    serializers.Serializer
):
    code = serializers.RegexField(
        regex=r"^\d{6}$",
        error_messages={
            "invalid":
                "کد باید ۶ رقم باشد."
        },
    )


class PasswordResetSetPasswordSerializer(
    serializers.Serializer
):
    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    new_password_confirm = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )

    def validate(self, attrs):
        if (
            attrs["new_password"]
            != attrs[
                "new_password_confirm"
            ]
        ):
            raise serializers.ValidationError({
                "new_password_confirm":
                    "تکرار رمز عبور صحیح نیست."
            })

        return attrs