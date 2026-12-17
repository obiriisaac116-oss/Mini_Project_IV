"""URLs for the public site, authentication, and role dashboards."""

from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.home, name="home"),
    path("accounts/login/", auth_views.LoginView.as_view(
        template_name="registration/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("accounts/register/", views.register, name="register"),
    # Password reset uses Django's tested flow with our styled templates.
    path("accounts/password-reset/", auth_views.PasswordResetView.as_view(
        template_name="registration/password_reset_form.html",
        html_email_template_name="registration/password_reset_email.html",
    ), name="password_reset"),
    path("accounts/password-reset/done/", auth_views.PasswordResetDoneView.as_view(
        template_name="registration/password_reset_done.html",
    ), name="password_reset_done"),
    path("accounts/password-reset-confirm/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="registration/password_reset_confirm.html",
        ), name="password_reset_confirm"),
    path("accounts/password-reset/complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="registration/password_reset_complete.html",
        ), name="password_reset_complete"),
    # Role dashboards. Each gains its full functionality in later stages.
    path("dashboard/", views.dashboard_redirect, name="dashboard_redirect"),
    path("dashboard/customer/", views.customer_dashboard,
         name="customer_dashboard"),
    path("dashboard/mechanic/", views.mechanic_dashboard,
         name="mechanic_dashboard"),
    path("dashboard/admin/", views.admin_dashboard,
         name="admin_dashboard"),
]
