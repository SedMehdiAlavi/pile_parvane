from django.urls import path

from core.audit_api_views import (
    AuditLogListAPIView,
    SecurityEventListAPIView,
)


app_name = "core-api"


urlpatterns = [
    path(
        "audit-logs/",
        AuditLogListAPIView.as_view(),
        name="audit-log-list",
    ),

    path(
        "security-events/",
        SecurityEventListAPIView.as_view(),
        name="security-event-list",
    ),
]