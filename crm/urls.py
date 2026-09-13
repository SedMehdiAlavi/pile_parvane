from rest_framework.routers import SimpleRouter

from crm.views import (
    ChildViewSet,
    LeadViewSet,
    ParentViewSet,
    RegistrationViewSet,
)


app_name = "crm"

router = SimpleRouter()

router.register(
    "leads",
    LeadViewSet,
    basename="lead",
)

router.register(
    "parents",
    ParentViewSet,
    basename="parent",
)

router.register(
    "children",
    ChildViewSet,
    basename="child",
)

router.register(
    "registrations",
    RegistrationViewSet,
    basename="registration",
)


urlpatterns = router.urls