from django.urls import path
from rest_framework.routers import SimpleRouter

from messaging.views import (
    GroupListAPIView,
    MessageViewSet,
)


app_name = "messaging"


router = SimpleRouter()

router.register(
    "messages",
    MessageViewSet,
    basename="message",
)


urlpatterns = [
    path(
        "message-groups/",
        GroupListAPIView.as_view(),
        name="group-list",
    ),
]

urlpatterns += router.urls