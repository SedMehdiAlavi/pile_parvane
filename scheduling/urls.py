from django.urls import path
from rest_framework.routers import SimpleRouter

from scheduling.views import (
    ProgramInstructorViewSet,
    ProgramViewSet,
)

from scheduling.views import SessionViewSet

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

urlpatterns = [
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
    *router.urls,
]