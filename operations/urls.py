from rest_framework.routers import SimpleRouter

from operations.views import (
    RoomViewSet,
    ServiceViewSet,
)

app_name = "operations"

router = SimpleRouter()

router.register(
    "services",
    ServiceViewSet,
    basename="service",
)

router.register(
    "rooms",
    RoomViewSet,
    basename="room",
)

urlpatterns = router.urls