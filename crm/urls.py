from rest_framework.routers import SimpleRouter

from crm.views import LeadViewSet


app_name = "crm"

router = SimpleRouter()

router.register(
    "leads",
    LeadViewSet,
    basename="lead",
)

urlpatterns = router.urls