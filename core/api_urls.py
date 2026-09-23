from django.urls import path

from core.audit_api_views import (
    AuditLogListAPIView,
    SecurityEventListAPIView,
)
from core.global_search import GlobalSearchAPIView


app_name = "core-api"


urlpatterns = [
    path(
        "global-search/",
        GlobalSearchAPIView.as_view(),
        name="global-search",
    ),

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