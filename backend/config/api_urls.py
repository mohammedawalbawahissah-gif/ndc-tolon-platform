from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.access.api import RoleGrantViewSet, RoleViewSet
from apps.accounts import api as accounts
from apps.audit.api import AuditEventViewSet
from apps.organization import api as organization

router = SimpleRouter()
router.register("accounts/users", accounts.OfficerViewSet, basename="officer")
router.register("access/roles", RoleViewSet, basename="role")
router.register("access/grants", RoleGrantViewSet, basename="grant")
router.register("organization/constituencies", organization.ConstituencyViewSet, basename="constituency")
router.register("organization/areas", organization.ElectoralAreaViewSet, basename="area")
router.register("organization/branches", organization.BranchViewSet, basename="branch")
router.register("organization/positions", organization.PositionViewSet, basename="position")
router.register("audit/events", AuditEventViewSet, basename="auditevent")

urlpatterns = [
    path("public/", include("apps.core.urls")),
    path("auth/csrf/", accounts.CsrfView.as_view(), name="csrf"),
    path("auth/login/", accounts.LoginView.as_view(), name="login"),
    path("auth/logout/", accounts.LogoutView.as_view(), name="logout"),
    path("auth/me/", accounts.MeView.as_view(), name="me"),
    path("auth/password/", accounts.PasswordChangeView.as_view(), name="password"),
    *router.urls,
]
