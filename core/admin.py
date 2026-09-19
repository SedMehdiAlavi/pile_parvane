from django.contrib import admin

from core.models import (
    AuditLog,
    SecurityEvent,
)


@admin.register(AuditLog)
class AuditLogAdmin(
    admin.ModelAdmin
):
    list_display = (
        "created_at",
        "organization",
        "actor",
        "action",
        "app_label",
        "model_name",
        "object_id",
    )

    list_filter = (
        "action",
        "app_label",
        "model_name",
    )

    search_fields = (
        "object_repr",
        "message",
        "actor__username",
        "ip_address",
    )

    readonly_fields = [
        field.name
        for field
        in AuditLog._meta.fields
    ]


@admin.register(SecurityEvent)
class SecurityEventAdmin(
    admin.ModelAdmin
):
    list_display = (
        "created_at",
        "organization",
        "event_type",
        "severity",
        "actor",
        "target_user",
        "ip_address",
    )

    list_filter = (
        "event_type",
        "severity",
    )

    search_fields = (
        "identifier",
        "message",
        "actor__username",
        "target_user__username",
        "ip_address",
    )

    readonly_fields = [
        field.name
        for field
        in SecurityEvent._meta.fields
    ]