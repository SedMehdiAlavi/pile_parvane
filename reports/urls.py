from django.urls import path

from reports.views import (
    ReportPreviewAPIView,
    ReportsDashboardAPIView,
    ReportSendAPIView,
)


app_name = "reports"


urlpatterns = [
    path(
        "dashboard/",
        ReportsDashboardAPIView.as_view(),
        name="dashboard",
    ),

    path(
        "preview/",
        ReportPreviewAPIView.as_view(),
        name="preview",
    ),

    path(
        "send/",
        ReportSendAPIView.as_view(),
        name="send",
    ),
]