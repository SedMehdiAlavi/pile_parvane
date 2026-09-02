from rest_framework.routers import SimpleRouter

from scheduling.views import ProgramViewSet


app_name = "scheduling"

router = SimpleRouter()

router.register(
    "programs",
    ProgramViewSet,
    basename="program",
)

urlpatterns = router.urls