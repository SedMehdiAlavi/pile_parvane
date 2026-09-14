from django.db.models import Q
from django.utils import timezone
from rest_framework import (
    mixins,
    status,
    viewsets,
)
from rest_framework.decorators import action
from rest_framework.permissions import (
    IsAuthenticated,
)
from rest_framework.response import Response

from messaging.models import (
    Message,
    MessageDelivery,
)
from messaging.permissions import (
    MessagePermission,
)
from messaging.serializers import (
    MessageCreateSerializer,
    MessageDeliverySerializer,
    MessageSerializer,
)
from messaging.services import (
    dispatch_message,
)


class MessageViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = [
        IsAuthenticated,
        MessagePermission,
    ]

    def get_queryset(self):
        user = self.request.user

        queryset = (
            Message.objects
            .select_related(
                "organization",
                "sender",
                "group",
                "program",
            )
            .prefetch_related(
                "deliveries",
            )
            .order_by("-created_at")
        )

        if not user.is_superuser:
            queryset = queryset.filter(
                organization_id=user.organization_id
            )

        box = self.request.query_params.get(
            "box"
        )

        if box == "inbox":
            queryset = queryset.filter(
                deliveries__user=user,
                deliveries__channel=(
                    MessageDelivery.Channel.IN_APP
                ),
            ).distinct()

        elif box == "sent":
            queryset = queryset.filter(
                sender=user
            )

        elif (
            not user.is_superuser
            and self.action in {
                "list",
                "retrieve",
                "mark_read",
            }
        ):
            queryset = queryset.filter(
                Q(sender=user)
                |
                Q(
                    deliveries__user=user,
                    deliveries__channel=(
                        MessageDelivery.Channel.IN_APP
                    ),
                )
            ).distinct()

        search = (
            self.request.query_params
            .get("search", "")
            .strip()
        )

        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                |
                Q(body__icontains=search)
            )

        message_status = (
            self.request.query_params
            .get("status")
        )

        if message_status:
            queryset = queryset.filter(
                status=message_status
            )

        priority = (
            self.request.query_params
            .get("priority")
        )

        if priority:
            queryset = queryset.filter(
                priority=priority
            )

        return queryset


    def get_serializer_class(self):
        if self.action == "create":
            return MessageCreateSerializer

        return MessageSerializer


    def create(
        self,
        request,
        *args,
        **kwargs,
    ):
        operation_id = (
            request.data.get(
                "operation_id"
            )
        )


        if operation_id:
            existing = (
                Message.objects
                .filter(
                    operation_id=operation_id
                )
                .first()
            )

            if existing:
                return Response(
                    MessageSerializer(
                        existing,
                        context={
                            "request": request,
                        },
                    ).data,
                    status=status.HTTP_200_OK,
                )


        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        message = serializer.save()


        if (
            message.schedule_type
            == Message.ScheduleType.NOW
        ):
            message = dispatch_message(
                message.id
            )


        return Response(
            MessageSerializer(
                message,
                context={
                    "request": request,
                },
            ).data,
            status=status.HTTP_201_CREATED,
        )


    @action(
        detail=True,
        methods=["post"],
        url_path="mark-read",
    )
    def mark_read(
        self,
        request,
        pk=None,
    ):
        message = self.get_object()

        message.deliveries.filter(
            user=request.user,
            channel=(
                MessageDelivery
                .Channel.IN_APP
            ),
            read_at__isnull=True,
        ).update(
            read_at=timezone.now()
        )

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )


    @action(
        detail=True,
        methods=["get"],
    )
    def deliveries(
        self,
        request,
        pk=None,
    ):
        message = self.get_object()

        queryset = (
            message.deliveries
            .select_related(
                "user",
                "parent",
            )
            .order_by(
                "-created_at"
            )
        )

        return Response(
            MessageDeliverySerializer(
                queryset,
                many=True,
            ).data
        )
        
    @action(
        detail=False,
        methods=["get"],
        url_path="unread-count",
    )
    def unread_count(
        self,
        request,
    ):
        count = (
            MessageDelivery.objects
            .filter(
                user=request.user,
                channel=(
                    MessageDelivery
                    .Channel.IN_APP
                ),
                read_at__isnull=True,
            )
            .count()
        )

        return Response({
            "count": count,
        })