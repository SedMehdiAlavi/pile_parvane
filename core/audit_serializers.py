from rest_framework import serializers

from core.models import (
    AuditLog,
    SecurityEvent,
)


class AuditLogSerializer(
    serializers.ModelSerializer
):
    action_display = serializers.CharField(
        source="get_action_display",
        read_only=True,
    )

    organization_name = (
        serializers.CharField(
            source="organization.name",
            read_only=True,
        )
    )

    actor_name = (
        serializers.SerializerMethodField()
    )

    class Meta:
        model = AuditLog

        fields = (
            "id",
            "organization",
            "organization_name",
            "actor",
            "actor_name",
            "action",
            "action_display",
            "app_label",
            "model_name",
            "object_id",
            "object_repr",
            "message",
            "changes",
            "metadata",
            "ip_address",
            "user_agent",
            "request_path",
            "request_method",
            "created_at",
        )

        read_only_fields = fields

    def get_actor_name(
        self,
        obj,
    ):
        if obj.actor is None:
            return "سیستم"

        return (
            obj.actor.get_full_name()
            or obj.actor.username
        )


class SecurityEventSerializer(
    serializers.ModelSerializer
):
    event_type_display = (
        serializers.CharField(
            source="get_event_type_display",
            read_only=True,
        )
    )

    severity_display = (
        serializers.CharField(
            source="get_severity_display",
            read_only=True,
        )
    )

    organization_name = (
        serializers.CharField(
            source="organization.name",
            read_only=True,
        )
    )

    actor_name = (
        serializers.SerializerMethodField()
    )

    target_user_name = (
        serializers.SerializerMethodField()
    )

    class Meta:
        model = SecurityEvent

        fields = (
            "id",
            "organization",
            "organization_name",
            "actor",
            "actor_name",
            "target_user",
            "target_user_name",
            "event_type",
            "event_type_display",
            "severity",
            "severity_display",
            "identifier",
            "message",
            "metadata",
            "ip_address",
            "user_agent",
            "request_path",
            "created_at",
        )

        read_only_fields = fields

    def get_actor_name(
        self,
        obj,
    ):
        if obj.actor is None:
            return "سیستم"

        return (
            obj.actor.get_full_name()
            or obj.actor.username
        )

    def get_target_user_name(
        self,
        obj,
    ):
        if obj.target_user is None:
            return ""

        return (
            obj.target_user.get_full_name()
            or obj.target_user.username
        )