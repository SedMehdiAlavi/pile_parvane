from rest_framework.routers import SimpleRouter

from operations.views import ServiceViewSet


app_name = "operations"

router = SimpleRouter()

router.register(
    "services",
    ServiceViewSet,
    basename="service",
)

urlpatterns = router.urls