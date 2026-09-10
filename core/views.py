from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.views.generic import TemplateView


class HomeView(TemplateView):
    template_name = "public/home.html"


class PanelLoginView(LoginView):
    template_name = "accounts/login.html"
    redirect_authenticated_user = True


class PanelLogoutView(LogoutView):
    pass


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "panel/dashboard.html"