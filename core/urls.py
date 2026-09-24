from django.urls import path
from core.views import *
from core.health_views import HealthCheckView

from core.public_registration_views import (
    PublicReceiptUploadView,
    PublicRegistrationSubmitView,
    PublicRegistrationView,
)


app_name = "core"


urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health"),
    path("", HomeView.as_view(), name="home"),

    path(
        "login/",
        PanelLoginView.as_view(),
        name="login",
    ),

    path(
        "logout/",
        PanelLogoutView.as_view(),
        name="logout",
    ),

    path(
        "panel/",
        DashboardView.as_view(),
        name="dashboard",
    ),
    
    path(
        "panel/program-types/",
        ProgramTypesPageView.as_view(),
        name="program-types",
    ),

    path(
        "panel/services/",
        ServicesPageView.as_view(),
        name="services",
    ),
    
    path(
        "panel/rooms/",
        RoomsPageView.as_view(),
        name="rooms",
    ),
    
    path(
        "panel/instructors/",
        InstructorsPageView.as_view(),
        name="instructors",
    ),
    
    path(
        "panel/programs/",
        ProgramsPageView.as_view(),
        name="programs",
    ),
    
    path(
        "panel/sessions/",
        SessionsPageView.as_view(),
        name="sessions",
    ),
    
    path(
        "panel/leads/",
        LeadsPageView.as_view(),
        name="leads",
    ),

    path(
        "panel/follow-ups/",
        FollowUpsPageView.as_view(),
        name="follow-ups",
    ),
    
    path(
        "panel/users/",
        UsersPageView.as_view(),
        name="users",
    ),
    
    path(
        "panel/organizations/",
        OrganizationsPageView.as_view(),
        name="organizations",
    ),
    
    path(
        "panel/calendar/",
        CalendarPageView.as_view(),
        name="calendar",
    ),
    
    path(
        "panel/attendance/",
        AttendancePageView.as_view(),
        name="attendance",
    ),
    
    path(
        "panel/registrations/",
        RegistrationsPageView.as_view(),
        name="registrations",
    ),
    
    path(
        "panel/customers/",
        CustomersPageView.as_view(),
        name="customers",
    ),
    
    path(
        "register/<slug:organization_slug>/",
        PublicRegistrationView.as_view(),
        name="public-registration",
    ),

    path(
        "register/<slug:organization_slug>/submit/",
        PublicRegistrationSubmitView.as_view(),
        name="public-registration-submit",
    ),

    path(
        "register/<slug:organization_slug>/receipt/",
        PublicReceiptUploadView.as_view(),
        name="public-receipt-upload",
    ),
    
    path(
        "panel/messages/",
        MessagesPageView.as_view(),
        name="messages",
    ),
    
    path(
        "panel/instructor-unavailability/",
        InstructorUnavailabilityPageView.as_view(),
        name="instructor-unavailability",
    ),
    
    path(
        "panel/calendar-overrides/",
        CalendarOverridesPageView.as_view(),
        name="calendar-overrides",
    ),
    
    path(
        "panel/disruptions/",
        DisruptionsPageView.as_view(),
        name="disruptions",
    ),
    
    path(
        "signup/<slug:organization_slug>/",
        PublicSignupView.as_view(),
        name="signup",
    ),

    path(
        "signup/<slug:organization_slug>/verify/<uuid:public_id>/",
        PublicSignupVerifyView.as_view(),
        name="signup-verify",
    ),

    path(
        "panel/access-requests/",
        AccessRequestsPageView.as_view(),
        name="access-requests",
    ),
    
    path(
        "password-reset/",
        PasswordResetPageView.as_view(),
        name="password-reset",
    ),

    path(
        "password-reset/<uuid:public_id>/verify/",
        PasswordResetVerifyPageView.as_view(),
        name="password-reset-verify",
    ),

    path(
        "password-reset/<uuid:public_id>/new-password/",
        PasswordResetNewPasswordPageView.as_view(),
        name="password-reset-new",
    ),
    
    path(
        "panel/logs/",
        LogsPageView.as_view(),
        name="logs",
    ),
    
    path(
        "panel/reports/",
        ReportsSendingCenterPageView.as_view(),
        name="reports",
    ),
    
    path(
        "panel/reports/schedules/",
        SendingCenterSchedulePageView.as_view(),
        name="report-schedules",
    ),
    
    path(
        "about/",
        AboutView.as_view(),
        name="about",
    ),

    path(
        "contact/",
        ContactView.as_view(),
        name="contact",
    ),
]