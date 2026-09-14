from django.contrib.auth.models import Group
from django.core.exceptions import (
    ValidationError as DjangoValidationError,
)
from django.utils import timezone
from rest_framework import serializers

from accounts.models import User
from accounts.serializers import (
    UserSummarySerializer,
)
from crm.models import Parent
from messaging.models import (
    Message,
    MessageDelivery,
)
from organizations.models import Organization
from scheduling.models import Program


class MessageSerializer(
    serializers.ModelSerializer
):
    sender = UserSummarySerializer(
        read_only=True,
    )

    priority_display = serializers.CharField(
        source="get_priority_display",
        read_only=True,
    )

    status_display = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    unread = serializers.SerializerMethodField()

    bale_sent = serializers.SerializerMethodField()
    bale_failed = serializers.SerializerMethodField()

    class Meta:
        model = Message

        fields = (
            "id",
            "organization_id",
            "sender",
            "title",
            "body",
            "priority",
            "priority_display",
            "audience",
            "recipient_mode",
            "channel_in_app",
            "channel_bale",
            "schedule_type",
            "status",
            "status_display",
            "scheduled_at",
            "next_run_at",
            "repeat_until",
            "last_sent_at",
            "related_type",
            "related_id",
            "unread",
            "bale_sent",
            "bale_failed",
            "created_at",
            "updated_at",
        )

    def get_unread(self, message):
        request = self.context.get(
            "request"
        )

        if (
            not request
            or not request.user.is_authenticated
        ):
            return False

        return message.deliveries.filter(
            user=request.user,
            channel=(
                MessageDelivery
                .Channel.IN_APP
            ),
            read_at__isnull=True,
        ).exists()

    def get_bale_sent(self, message):
        return message.deliveries.filter(
            channel=(
                MessageDelivery
                .Channel.BALE
            ),
            status=(
                MessageDelivery
                .Status.SENT
            ),
        ).count()

    def get_bale_failed(self, message):
        return message.deliveries.filter(
            channel=(
                MessageDelivery
                .Channel.BALE
            ),
            status=(
                MessageDelivery
                .Status.FAILED
            ),
        ).count()


class MessageCreateSerializer(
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

    title = serializers.CharField(
        max_length=250,
    )

    body = serializers.CharField()

    priority = serializers.ChoiceField(
        choices=Message.Priority.choices,
        default=Message.Priority.NORMAL,
    )

    audience = serializers.ChoiceField(
        choices=Message.Audience.choices,
        default=Message.Audience.USERS,
    )

    recipient_mode = serializers.ChoiceField(
        choices=(
            Message
            .RecipientMode
            .choices
        ),
    )

    recipient_user_ids = (
        serializers.PrimaryKeyRelatedField(
            queryset=User.objects.filter(
                is_active=True
            ),
            many=True,
            required=False,
        )
    )

    recipient_parent_ids = (
        serializers.PrimaryKeyRelatedField(
            queryset=Parent.objects.all(),
            many=True,
            required=False,
        )
    )

    group_id = serializers.PrimaryKeyRelatedField(
        source="group",
        queryset=Group.objects.all(),
        required=False,
        allow_null=True,
    )

    program_id = (
        serializers.PrimaryKeyRelatedField(
            source="program",
            queryset=Program.objects.all(),
            required=False,
            allow_null=True,
        )
    )

    channel_in_app = serializers.BooleanField(
        default=True,
    )

    channel_bale = serializers.BooleanField(
        default=False,
    )

    schedule_type = serializers.ChoiceField(
        choices=(
            Message
            .ScheduleType
            .choices
        ),
        default=Message.ScheduleType.NOW,
    )

    scheduled_at = serializers.DateTimeField(
        required=False,
        allow_null=True,
    )

    repeat_until = serializers.DateTimeField(
        required=False,
        allow_null=True,
    )

    operation_id = serializers.UUIDField(
        required=False,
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


        audience = attrs["audience"]

        mode = attrs["recipient_mode"]

        users = attrs.get(
            "recipient_user_ids",
            [],
        )

        parents = attrs.get(
            "recipient_parent_ids",
            [],
        )

        group = attrs.get("group")
        program = attrs.get("program")


        if (
            not attrs["channel_in_app"]
            and not attrs["channel_bale"]
        ):
            raise serializers.ValidationError(
                "حداقل یک کانال ارسال را انتخاب کنید."
            )


        if (
            audience
            == Message.Audience.PARENTS
            and attrs["channel_in_app"]
        ):
            raise serializers.ValidationError({
                "channel_in_app":
                    "پیام والدین فقط از طریق بله قابل ارسال است."
            })


        if (
            mode
            == Message.RecipientMode.SELECTED
        ):
            if (
                audience
                == Message.Audience.USERS
                and not users
            ):
                raise serializers.ValidationError({
                    "recipient_user_ids":
                        "حداقل یک کاربر را انتخاب کنید."
                })

            if (
                audience
                == Message.Audience.PARENTS
                and not parents
            ):
                raise serializers.ValidationError({
                    "recipient_parent_ids":
                        "حداقل یک والد را انتخاب کنید."
                })


        if (
            mode
            == Message.RecipientMode.GROUP
        ):
            if (
                audience
                != Message.Audience.USERS
                or group is None
            ):
                raise serializers.ValidationError({
                    "group_id":
                        "نقش معتبر را انتخاب کنید."
                })


        if (
            mode
            == Message.RecipientMode.PROGRAM
        ):
            if (
                audience
                != Message.Audience.PARENTS
                or program is None
            ):
                raise serializers.ValidationError({
                    "program_id":
                        "برنامه معتبر را انتخاب کنید."
                })


        for user in users:
            if (
                user.organization_id
                != organization.id
            ):
                raise serializers.ValidationError({
                    "recipient_user_ids":
                        "کاربر متعلق به این مجموعه نیست."
                })


        for parent in parents:
            if (
                parent.organization_id
                != organization.id
            ):
                raise serializers.ValidationError({
                    "recipient_parent_ids":
                        "والد متعلق به این مجموعه نیست."
                })


        if (
            program
            and program.organization_id
            != organization.id
        ):
            raise serializers.ValidationError({
                "program_id":
                    "برنامه متعلق به این مجموعه نیست."
            })


        schedule_type = attrs[
            "schedule_type"
        ]

        scheduled_at = attrs.get(
            "scheduled_at"
        )


        if (
            schedule_type
            != Message.ScheduleType.NOW
            and scheduled_at is None
        ):
            raise serializers.ValidationError({
                "scheduled_at":
                    "زمان شروع الزامی است."
            })


        if (
            scheduled_at
            and scheduled_at
            < timezone.now()
        ):
            raise serializers.ValidationError({
                "scheduled_at":
                    "زمان شروع نمی‌تواند در گذشته باشد."
            })


        repeat_until = attrs.get(
            "repeat_until"
        )

        if (
            repeat_until
            and scheduled_at
            and repeat_until
            < scheduled_at
        ):
            raise serializers.ValidationError({
                "repeat_until":
                    "زمان پایان تکرار نامعتبر است."
            })


        return attrs

    def create(self, validated_data):
        users = validated_data.pop(
            "recipient_user_ids",
            [],
        )

        parents = validated_data.pop(
            "recipient_parent_ids",
            [],
        )


        schedule_type = (
            validated_data[
                "schedule_type"
            ]
        )


        if (
            schedule_type
            == Message.ScheduleType.NOW
        ):
            status = Message.Status.PENDING
            next_run_at = None

        else:
            status = (
                Message.Status.SCHEDULED
            )

            next_run_at = (
                validated_data[
                    "scheduled_at"
                ]
            )


        message = Message(
            sender=(
                self.context[
                    "request"
                ].user
            ),
            status=status,
            next_run_at=next_run_at,
            **validated_data,
        )


        try:
            message.full_clean()

        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict
            ) from exc


        message.save()

        message.recipient_users.set(
            users
        )

        message.recipient_parents.set(
            parents
        )


        return message


class MessageDeliverySerializer(
    serializers.ModelSerializer
):
    recipient = serializers.SerializerMethodField()

    class Meta:
        model = MessageDelivery

        fields = (
            "id",
            "message_id",
            "channel",
            "status",
            "recipient",
            "parts",
            "error",
            "sent_at",
            "read_at",
            "created_at",
        )

    def get_recipient(self, delivery):
        if delivery.user_id:
            return (
                delivery.user.get_full_name()
                or delivery.user.username
            )

        if delivery.parent_id:
            return delivery.parent.name

        return "—"