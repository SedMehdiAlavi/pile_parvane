from rest_framework.routers import SimpleRouter

from crm.views import (
    ChildViewSet, LeadViewSet,
    ParentViewSet, RegistrationViewSet,
    AttendanceViewSet,
    FollowUpViewSet,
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

router.register(
    "attendance",
    AttendanceViewSet,
    basename="attendance",
)

router.register(
    "follow-ups",
    FollowUpViewSet,
    basename="followup",
)


urlpatterns = router.urls