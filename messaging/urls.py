from django.urls import path
from rest_framework.routers import SimpleRouter

from messaging.views import (
    GroupListAPIView,
    MessageViewSet,
    BaleTargetViewSet,
    ReportScheduleViewSet,
    ReportDeliveryListAPIView
)


app_name = "messaging"


router = SimpleRouter()

router.register(
    "messages",
    MessageViewSet,
    basename="message",
)

router.register(
    "bale-targets",
    BaleTargetViewSet,
    basename="bale-target",
)

router.register(
    "report-schedules",
    ReportScheduleViewSet,
    basename="report-schedule",
)


urlpatterns = [
    path(
        "message-groups/",
        GroupListAPIView.as_view(),
        name="group-list",
    ),
    
    path(
        "report-deliveries/",
        ReportDeliveryListAPIView.as_view(),
        name="report-delivery-list",
    ),
]

urlpatterns += router.urls