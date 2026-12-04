from django.urls import path

from . import views

urlpatterns = [
    path("csrf/", views.CsrfView.as_view()),
    path("register/", views.RegisterView.as_view()),
    path("login/", views.LoginView.as_view()),
    path("logout/", views.LogoutView.as_view()),
    path("token/", views.TokenView.as_view()),
    path("me/", views.MeView.as_view()),
    path("me/export/", views.ExportView.as_view()),
    path("2fa/setup/", views.TwoFactorSetupView.as_view()),
    path("2fa/confirm/", views.TwoFactorConfirmView.as_view()),
    path("2fa/disable/", views.TwoFactorDisableView.as_view()),
]
