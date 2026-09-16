from django.contrib.auth import get_user_model
from rest_framework import serializers

from accounts.serializers import UserSummarySerializer
from operations.models import Room
from operations.serializers import (
    InstructorSummarySerializer,
    RoomSummarySerializer,
)
from organizations.models import Organization
from organizations.serializers import (
    OrganizationSummarySerializer,
)
from scheduling.models import (
    Disruption,
    Session,
)


User = get_user_model()


class DisruptionSerializer(
    serializers.ModelSerializer
):
    organization = OrganizationSummarySerializer(
        read_only=True,
    )

    created_by = UserSummarySerializer(
        read_only=True,
    )

    follow_up_by = UserSummarySerializer(
        read_only=True,
    )

    resolved_by = UserSummarySerializer(
        read_only=True,
    )

    rooms = RoomSummarySerializer(
        many=True,
        read_only=True,
    )

    instructors = InstructorSummarySerializer(
        many=True,
        read_only=True,
    )

    disruption_type_display = serializers.CharField(
        source="get_disruption_type_display",
        read_only=True,
    )

    scope_display = serializers.CharField(
        source="get_scope_display",
        read_only=True,
    )

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    affected_sessions_count = (
        serializers.SerializerMethodField()
    )

    pending_makeup_count = (
        serializers.SerializerMethodField()
    )

    class Meta:
        model = Disruption

        fields = (
            "id",
            "organization",
            "disruption_type",
            "disruption_type_display",
            "scope",
            "scope_display",
            "starts_at",
            "ends_at",
            "affects_all",
            "rooms",
            "instructors",
            "reason",
            "reported_at",
            "created_by",
            "follow_up_by",
            "status",
            "status_display",
            "resolved_at",
            "resolved_by",
            "affected_sessions_count",
            "pending_makeup_count",
            "created_at",
            "updated_at",
        )

        read_only_fields = fields

    def get_affected_sessions_count(
        self,
        disruption,
    ):
        return disruption.affected_sessions.count()

    def get_pending_makeup_count(
        self,
        disruption,
    ):
        return (
            disruption
            .affected_sessions
            .filter(
                makeup_status__in=[
                    Session.MakeupStatus.PENDING,
                    Session.MakeupStatus.PROPOSED,
                    Session.MakeupStatus.SCHEDULED,
                ]
            )
            .count()
        )


class DisruptionCreateSerializer(
    serializers.Serializer
):
    organization_id = (
        serializers.PrimaryKeyRelatedField(
            source="organization",
            queryset=(
                Organization.objects
                .filter(is_active=True)
            ),
            required=False,
        )
    )

    disruption_type = serializers.ChoiceField(
        choices=Disruption.Type.choices,
    )

    scope = serializers.ChoiceField(
        choices=Disruption.Scope.choices,
    )

    starts_at = serializers.DateTimeField()

    ends_at = serializers.DateTimeField()

    affects_all = serializers.BooleanField(
        default=False,
    )

    room_ids = serializers.ListField(
        child=serializers.IntegerField(
            min_value=1,
        ),
        required=False,
        default=list,
    )

    instructor_ids = serializers.ListField(
        child=serializers.IntegerField(
            min_value=1,
        ),
        required=False,
        default=list,
    )

    session_ids = serializers.ListField(
        child=serializers.IntegerField(
            min_value=1,
        ),
        required=False,
        default=list,
    )

    reason = serializers.CharField()

    follow_up_by_id = (
        serializers.PrimaryKeyRelatedField(
            source="follow_up_by",
            queryset=User.objects.filter(
                is_active=True,
            ),
            required=False,
            allow_null=True,
        )
    )

    def validate(self, attrs):
        actor = self.context[
            "request"
        ].user

        organization = attrs.get(
            "organization"
        )

        if actor.is_superuser:
            if organization is None:
                raise serializers.ValidationError({
                    "organization_id":
                        "انتخاب مجموعه الزامی است."
                })

        else:
            organization = actor.organization

            attrs["organization"] = (
                organization
            )


        if (
            attrs["ends_at"]
            <= attrs["starts_at"]
        ):
            raise serializers.ValidationError({
                "ends_at":
                    "زمان پایان باید بعد از زمان شروع باشد."
            })


        follow_up_by = attrs.get(
            "follow_up_by"
        )

        if (
            follow_up_by
            and not follow_up_by.is_superuser
            and follow_up_by.organization_id
            != organization.id
        ):
            raise serializers.ValidationError({
                "follow_up_by_id":
                    "مسئول پیگیری باید متعلق به همین مجموعه باشد."
            })


        if (
            attrs["scope"]
            == Disruption.Scope.SESSION
            and not attrs.get(
                "session_ids"
            )
        ):
            raise serializers.ValidationError({
                "session_ids":
                    "حداقل یک جلسه را انتخاب کنید."
            })


        if (
            attrs["scope"]
            == Disruption.Scope.TIME_RANGE
            and not attrs["affects_all"]
            and not attrs.get("room_ids")
            and not attrs.get(
                "instructor_ids"
            )
        ):
            raise serializers.ValidationError({
                "affects_all":
                    "اتاق، مربی یا گزینه تمام جلسات را انتخاب کنید."
            })


        return attrs


class MakeupPreviewSerializer(
    serializers.Serializer
):
    room_id = serializers.PrimaryKeyRelatedField(
        source="room",
        queryset=Room.objects.filter(
            is_active=True,
        ),
    )

    starts_at = serializers.DateTimeField()

    ends_at = serializers.DateTimeField()

    def validate(self, attrs):
        if (
            attrs["ends_at"]
            <= attrs["starts_at"]
        ):
            raise serializers.ValidationError({
                "ends_at":
                    "زمان پایان باید بعد از زمان شروع باشد."
            })

        return attrs


class MakeupCreateSerializer(
    MakeupPreviewSerializer
):
    allow_override = serializers.BooleanField(
        default=False,
    )

    override_reason = serializers.CharField(
        required=False,
        allow_blank=True,
        default="",
    )

    def validate(self, attrs):
        attrs = super().validate(
            attrs
        )

        if (
            attrs["allow_override"]
            and not attrs[
                "override_reason"
            ].strip()
        ):
            raise serializers.ValidationError({
                "override_reason":
                    "برای Override ثبت دلیل الزامی است."
            })

        return attrs


class WaiveMakeupSerializer(
    serializers.Serializer
):
    reason = serializers.CharField()

    def validate_reason(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "ثبت دلیل الزامی است."
            )

        return value