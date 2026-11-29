from django.urls import include, path
from rest_framework.routers import SimpleRouter

from apps.access.api import RoleGrantViewSet, RoleViewSet
from apps.accounts import api as accounts
from apps.analytics.api import AnalyticsExportView, SummaryView
from apps.audit.api import AuditEventViewSet
from apps.communications.api import NoticeViewSet
from apps.contact import api as contact
from apps.documents.api import DocumentViewSet
from apps.events import api as events
from apps.leadership import api as leadership
from apps.media_library import api as media
from apps.meetings.api import MeetingViewSet
from apps.membership.api import ExportView, MemberViewSet
from apps.notifications.api import NotificationViewSet
from apps.organization import api as organization
from apps.publications import api as publications
from apps.reports.api import ReportViewSet
from apps.tasks.api import TaskViewSet
from config.lookups import LookupView

router = SimpleRouter()
router.register("accounts/users", accounts.OfficerViewSet, basename="officer")
router.register("access/roles", RoleViewSet, basename="role")
router.register("access/grants", RoleGrantViewSet, basename="grant")
router.register("organization/constituencies", organization.ConstituencyViewSet, basename="constituency")
router.register("organization/areas", organization.ElectoralAreaViewSet, basename="area")
router.register("organization/branches", organization.BranchViewSet, basename="branch")
router.register("organization/positions", organization.PositionViewSet, basename="position")
router.register("audit/events", AuditEventViewSet, basename="auditevent")
router.register("media/assets", media.MediaAssetViewSet, basename="mediaasset")
router.register("media/albums", media.AlbumViewSet, basename="album")
router.register("leadership/leaders", leadership.LeaderViewSet, basename="leader")
router.register("leadership/assignments", leadership.LeaderAssignmentViewSet, basename="leaderassignment")
router.register("content/publications", publications.PublicationViewSet, basename="publication")
router.register("content/categories", publications.CategoryViewSet, basename="category")
router.register("content/pages", publications.SitePageViewSet, basename="sitepage")
router.register("content/site-profile", publications.SiteProfileViewSet, basename="siteprofile")
router.register("events/events", events.EventViewSet, basename="event")
router.register("events/registrations", events.EventRegistrationViewSet, basename="eventregistration")
router.register("contact/enquiries", contact.EnquiryViewSet, basename="enquiry")
router.register("work/reports", ReportViewSet, basename="report")
router.register("work/documents", DocumentViewSet, basename="document")
router.register("work/meetings", MeetingViewSet, basename="meeting")
router.register("work/tasks", TaskViewSet, basename="task")
router.register("work/notices", NoticeViewSet, basename="notice")
router.register("membership/members", MemberViewSet, basename="member")
router.register("notifications", NotificationViewSet, basename="notification")

urlpatterns = [
    path("public/", include("apps.website.urls")),
    path("auth/csrf/", accounts.CsrfView.as_view(), name="csrf"),
    path("auth/login/", accounts.LoginView.as_view(), name="login"),
    path("auth/logout/", accounts.LogoutView.as_view(), name="logout"),
    path("auth/me/", accounts.MeView.as_view(), name="me"),
    path("auth/password/", accounts.PasswordChangeView.as_view(), name="password"),
    path("auth/2fa/", accounts.TwoFactorView.as_view(), name="two-factor"),
    path("auth/2fa/setup/", accounts.TwoFactorSetupView.as_view(), name="two-factor-setup"),
    path("auth/2fa/confirm/", accounts.TwoFactorConfirmView.as_view(), name="two-factor-confirm"),
    path("auth/2fa/disable/", accounts.TwoFactorDisableView.as_view(), name="two-factor-disable"),
    path("membership/export/", ExportView.as_view(), name="member-export"),
    path("analytics/summary/", SummaryView.as_view(), name="analytics-summary"),
    path("analytics/export/<slug:kind>/", AnalyticsExportView.as_view(), name="analytics-export"),
    path("lookups/<slug:kind>/", LookupView.as_view(), name="lookup"),
    *router.urls,
]
