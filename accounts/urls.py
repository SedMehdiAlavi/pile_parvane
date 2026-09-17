from django.urls import path
from rest_framework.routers import SimpleRouter

from accounts.views import (
    AccessRequestDetailAPIView,
    AccessRequestListCreateAPIView,
    ApproveAccessRequestAPIView,
    RejectAccessRequestAPIView,
    ResendAccessRequestCodeAPIView,
    UserViewSet,
    VerifyAccessRequestEmailAPIView,
)


app_name = "accounts"


router = SimpleRouter()

router.register(
    "users",
    UserViewSet,
    basename="user",
)


urlpatterns = [
    path(
        "accounts/access-requests/",
        AccessRequestListCreateAPIView.as_view(),
        name="access-request-list",
    ),

    path(
        "accounts/access-requests/<uuid:public_id>/verify-email/",
        VerifyAccessRequestEmailAPIView.as_view(),
        name="access-request-verify-email",
    ),

    path(
        "accounts/access-requests/<uuid:public_id>/resend-code/",
        ResendAccessRequestCodeAPIView.as_view(),
        name="access-request-resend-code",
    ),

    path(
        "accounts/access-requests/<int:pk>/",
        AccessRequestDetailAPIView.as_view(),
        name="access-request-detail",
    ),

    path(
        "accounts/access-requests/<int:pk>/approve/",
        ApproveAccessRequestAPIView.as_view(),
        name="access-request-approve",
    ),

    path(
        "accounts/access-requests/<int:pk>/reject/",
        RejectAccessRequestAPIView.as_view(),
        name="access-request-reject",
    ),
]


urlpatterns += router.urls