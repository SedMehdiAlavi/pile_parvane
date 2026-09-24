from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.views.generic import TemplateView
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.utils import timezone
from django.shortcuts import get_object_or_404
from crm.models import FollowUp, Lead
from operations.models import Instructor, Room, Service
from scheduling.models import Program, Session
from organizations.models import Organization

class HomeView(TemplateView):
    template_name = "public/home.html"


class PanelLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


class PanelLogoutView(LogoutView):
    pass


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "panel/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        user = self.request.user
        now = timezone.now()

        if user.is_superuser:
            services = Service.objects.all()
            rooms = Room.objects.all()
            instructors = Instructor.objects.all()
            programs = Program.objects.all()
            sessions = Session.objects.all()
            leads = Lead.objects.all()

        else:
            organization = user.organization

            services = Service.objects.filter(
                organization=organization,
            )

            rooms = Room.objects.filter(
                organization=organization,
            )

            instructors = Instructor.objects.filter(
                organization_memberships__organization=organization,
            ).distinct()

            programs = Program.objects.filter(
                organization=organization,
            )

            sessions = Session.objects.filter(
                program__organization=organization,
            )

            leads = Lead.objects.filter(
                organization=organization,
            )

        open_leads = leads.exclude(
            status__in=[
                Lead.Status.CONVERTED,
                Lead.Status.LOST,
            ],
        )

        upcoming_sessions = (
            sessions
            .filter(
                status=Session.Status.SCHEDULED,
                starts_at__gte=now,
            )
            .select_related(
                "program",
                "room",
            )
            .order_by("starts_at")
        )

        can_view_followups = user.has_perm("crm.view_followup")
        if can_view_followups:
            follow_ups = FollowUp.objects.filter(status=FollowUp.Status.OPEN)
            if not user.is_superuser:
                follow_ups = follow_ups.filter(organization=user.organization)
            follow_ups = follow_ups.select_related(
                "organization",
                "assigned_to",
                "lead",
                "registration",
                "parent",
                "child",
            )
            followups_today_count = follow_ups.filter(
                due_at__date=timezone.localdate(),
            ).count()
            overdue_followups_count = follow_ups.filter(due_at__lt=now).count()
            dashboard_followups = follow_ups.order_by("due_at", "id")[:6]
        else:
            followups_today_count = 0
            overdue_followups_count = 0
            dashboard_followups = []

        context.update({
            "active_services": services.filter(
                is_active=True,
            ).count(),

            "active_rooms": rooms.filter(
                is_active=True,
            ).count(),

            "active_instructors": instructors.filter(
                is_active=True,
            ).count(),

            "active_programs": programs.filter(
                status=Program.Status.ACTIVE,
            ).count(),

            "open_leads": open_leads.count(),

            "upcoming_sessions_count": (
                upcoming_sessions.count()
            ),

            "upcoming_sessions": upcoming_sessions[:5],
            "can_view_followups": can_view_followups,
            "followups_today_count": followups_today_count,
            "overdue_followups_count": overdue_followups_count,
            "dashboard_followups": dashboard_followups,
        })

        return context
    
    


class ProgramTypesPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/program_types/list.html"
    permission_required = "operations.view_programtype"
    raise_exception = True


class ServicesPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/services/list.html"
    permission_required = "operations.view_service"
    raise_exception = True
    
    
class RoomsPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/rooms/list.html"
    permission_required = "operations.view_room"
    raise_exception = True
    
    
class InstructorsPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/instructors/list.html"
    permission_required = "operations.view_instructor"
    raise_exception = True
    
    
class ProgramsPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/programs/list.html"
    permission_required = "scheduling.view_program"
    raise_exception = True
    
    
class SessionsPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/sessions/list.html"
    permission_required = "scheduling.view_session"
    raise_exception = True
    

class LeadsPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/leads/list.html"
    permission_required = "crm.view_lead"
    raise_exception = True


class FollowUpsPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/followups/list.html"
    permission_required = "crm.view_followup"
    raise_exception = True
    
    
class UsersPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/users/list.html"
    permission_required = "accounts.view_user"
    raise_exception = True
    
class OrganizationsPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/organizations/list.html"
    permission_required = "organizations.view_organization"
    raise_exception = True
    
class CalendarPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/calendar/index.html"
    permission_required = "scheduling.view_session"
    raise_exception = True
    
class AttendancePageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/attendance/list.html"
    permission_required = "crm.view_attendance"
    raise_exception = True
    
class RegistrationsPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/registrations/list.html"
    permission_required = "crm.view_registration"
    raise_exception = True
    
class CustomersPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/customers/list.html"
    permission_required = "crm.view_parent"
    raise_exception = True
    
class AboutView(TemplateView):
    template_name = "public/about.html"


class ContactView(TemplateView):
    template_name = "public/contact.html"
    
class MessagesPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = "panel/messages/index.html"
    permission_required = "messaging.view_message"
    raise_exception = True
    
class InstructorUnavailabilityPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = (
        "panel/instructor_unavailability/list.html"
    )

    permission_required = (
        "scheduling.view_instructorunavailability"
    )

    raise_exception = True
    
class CalendarOverridesPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = (
        "panel/calendar_overrides/list.html"
    )

    permission_required = (
        "scheduling.view_calendaroverride"
    )

    raise_exception = True
    
class DisruptionsPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = (
        "panel/disruptions/list.html"
    )

    permission_required = (
        "scheduling.view_disruption"
    )

    raise_exception = True
    

class PublicSignupView(
    TemplateView,
):
    template_name = (
        "accounts/signup.html"
    )

    def get_context_data(
        self,
        **kwargs,
    ):
        context = super().get_context_data(
            **kwargs
        )

        context["organization"] = (
            get_object_or_404(
                Organization,
                slug=self.kwargs[
                    "organization_slug"
                ],
                is_active=True,
            )
        )

        return context


class PublicSignupVerifyView(
    TemplateView,
):
    template_name = (
        "accounts/signup_verify.html"
    )

    def get_context_data(
        self,
        **kwargs,
    ):
        context = super().get_context_data(
            **kwargs
        )

        context["organization"] = (
            get_object_or_404(
                Organization,
                slug=self.kwargs[
                    "organization_slug"
                ],
                is_active=True,
            )
        )

        context["public_id"] = (
            self.kwargs[
                "public_id"
            ]
        )

        return context


class AccessRequestsPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = (
        "panel/access_requests/list.html"
    )

    permission_required = (
        "accounts.view_accessrequest"
    )

    raise_exception = True
    
class PasswordResetPageView(
    TemplateView,
):
    template_name = (
        "accounts/password_reset.html"
    )


class PasswordResetVerifyPageView(
    TemplateView,
):
    template_name = (
        "accounts/password_reset_verify.html"
    )

    def get_context_data(
        self,
        **kwargs,
    ):
        context = super().get_context_data(
            **kwargs
        )

        context["public_id"] = (
            self.kwargs["public_id"]
        )

        return context


class PasswordResetNewPasswordPageView(
    TemplateView,
):
    template_name = (
        "accounts/password_reset_new.html"
    )

    def get_context_data(
        self,
        **kwargs,
    ):
        context = super().get_context_data(
            **kwargs
        )

        context["public_id"] = (
            self.kwargs["public_id"]
        )

        return context
    
class LogsPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = (
        "panel/logs/index.html"
    )

    permission_required = (
        "core.view_auditlog"
    )

    raise_exception = True
    
class ReportsSendingCenterPageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):
    template_name = (
        "panel/reports/index.html"
    )

    permission_required = (
        "messaging.view_reports"
    )

    raise_exception = True
    
    
class SendingCenterSchedulePageView(
    LoginRequiredMixin,
    PermissionRequiredMixin,
    TemplateView,
):

    template_name = (
        "panel/reports/schedules.html"
    )


    permission_required = (
        "messaging.manage_report_schedule"
    )


    raise_exception = True