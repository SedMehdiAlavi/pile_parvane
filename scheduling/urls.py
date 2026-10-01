from django.urls import path
from rest_framework.routers import SimpleRouter

from scheduling.views import (
    ProgramInstructorViewSet, ProgramViewSet, SessionInstructorViewSet,
    SessionViewSet, InstructorUnavailabilityViewSet,
    CalendarOverrideViewSet, CalendarSettingsAPIView,
    DisruptionViewSet, OfficialHolidayViewSet,
)


app_name = "scheduling"


router = SimpleRouter()

router.register(
    "programs",
    ProgramViewSet,
    basename="program",
)

router.register(
    "sessions",
    SessionViewSet,
    basename="session",
)

router.register(
    "instructor-unavailability",
    InstructorUnavailabilityViewSet,
    basename="instructor-unavailability",
)

router.register(
    "disruptions",
    DisruptionViewSet,
    basename="disruption",
)


program_instructor_list = (
    ProgramInstructorViewSet.as_view({
        "get": "list",
        "post": "create",
    })
)

program_instructor_detail = (
    ProgramInstructorViewSet.as_view({
        "get": "retrieve",
        "put": "update",
        "patch": "partial_update",
        "delete": "destroy",
    })
)


session_instructor_list = (
    SessionInstructorViewSet.as_view({
        "get": "list",
        "post": "create",
    })
)

session_instructor_detail = (
    SessionInstructorViewSet.as_view({
        "get": "retrieve",
        "put": "update",
        "patch": "partial_update",
        "delete": "destroy",
    })
)

session_instructor_replace = (
    SessionInstructorViewSet.as_view({
        "post": "replace",
    })
)

router.register(
    "calendar-overrides",
    CalendarOverrideViewSet,
    basename="calendar-override",
)

router.register(
    "official-holidays",
    OfficialHolidayViewSet,
    basename="official-holiday",
)


urlpatterns = [
    # Program instructors
    path(
        "programs/<int:program_pk>/instructors/",
        program_instructor_list,
        name="program-instructor-list",
    ),
    path(
        (
            "programs/<int:program_pk>/"
            "instructors/<int:pk>/"
        ),
        program_instructor_detail,
        name="program-instructor-detail",
    ),

    # Session instructors
    path(
        "sessions/<int:session_pk>/instructors/",
        session_instructor_list,
        name="session-instructor-list",
    ),
    path(
        (
            "sessions/<int:session_pk>/"
            "instructors/<int:pk>/"
        ),
        session_instructor_detail,
        name="session-instructor-detail",
    ),
    path(
        (
            "sessions/<int:session_pk>/"
            "instructors/<int:pk>/replace/"
        ),
        session_instructor_replace,
        name="session-instructor-replace",
    ),
    path(
        "calendar-settings/",
        CalendarSettingsAPIView.as_view(),
        name="calendar-settings",
    ),

    # ProgramViewSet and SessionViewSet routes
    *router.urls,
]