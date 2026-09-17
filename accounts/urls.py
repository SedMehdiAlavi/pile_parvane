from django.urls import path
from rest_framework.routers import SimpleRouter

from accounts.views import (
    AccessRequestDetailAPIView,AccessRequestListCreateAPIView,
    ApproveAccessRequestAPIView,RejectAccessRequestAPIView,
    ResendAccessRequestCodeAPIView,UserViewSet,
    VerifyAccessRequestEmailAPIView,PasswordResetRequestAPIView,
    PasswordResetResendAPIView,PasswordResetSetPasswordAPIView,
    PasswordResetVerifyAPIView,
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
    
    path(
        "accounts/password-reset/",
        PasswordResetRequestAPIView.as_view(),
        name="password-reset",
    ),

    path(
        "accounts/password-reset/<uuid:public_id>/verify/",
        PasswordResetVerifyAPIView.as_view(),
        name="password-reset-verify",
    ),

    path(
        "accounts/password-reset/<uuid:public_id>/resend/",
        PasswordResetResendAPIView.as_view(),
        name="password-reset-resend",
    ),

    path(
        "accounts/password-reset/<uuid:public_id>/set-password/",
        PasswordResetSetPasswordAPIView.as_view(),
        name="password-reset-set-password",
    ),
]


urlpatterns += router.urls