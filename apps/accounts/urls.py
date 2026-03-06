from django.urls import path

from .api.views import (
    RegisterView,
    LoginView,
    LogoutView,
    RefreshView,
    ForgotPasswordView,
    ResetPasswordView,
    GoogleAuthView,
    MeView,
)

urlpatterns = [
    path("auth/register", RegisterView.as_view(), name="auth-register"),
    path("auth/login", LoginView.as_view(), name="auth-login"),
    path("auth/logout", LogoutView.as_view(), name="auth-logout"),
    path("auth/refresh", RefreshView.as_view(), name="auth-refresh"),
    path("auth/forgot-password", ForgotPasswordView.as_view(), name="auth-forgot-password"),
    path("auth/reset-password", ResetPasswordView.as_view(), name="auth-reset-password"),
    path("auth/google", GoogleAuthView.as_view(), name="auth-google"),
    path("me", MeView.as_view(), name="me"),
]
