"""Core API URL routes (mounted under /api/)."""
from django.urls import path
from .views import (
    AdminUserListView,
    AuditLogListView,
    HealthCheckView,
    LoginView,
    MeView,
    RefreshTokenView,
    RegisterView,
)

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="api-health"),
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/refresh/", RefreshTokenView.as_view(), name="auth-refresh"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("audit-logs/", AuditLogListView.as_view(), name="audit-logs"),
    path("admin/users/", AdminUserListView.as_view(), name="admin-users"),
]
