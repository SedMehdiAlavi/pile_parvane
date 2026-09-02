from rest_framework.routers import SimpleRouter

from operations.views import (
    InstructorViewSet,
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

router.register(
    "instructors",
    InstructorViewSet,
    basename="instructor",
)

urlpatterns = router.urls