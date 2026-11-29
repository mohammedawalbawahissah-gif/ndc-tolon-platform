from apps.access.models import RoleGrant
from apps.core.testing import ApiTestCase

GRANTS = "/api/v1/access/grants/"


class GrantApprovalTests(ApiTestCase):
    def setUp(self):
        self.admin = self.officer("it", "it_admin")
        self.secretary = self.officer("sec", "constituency_secretary")
        self.target = self.officer("target")

    def request_role(self, role="membership_admin", user=None, **extra):
        self.login_as(self.admin)
        return self.post(GRANTS, {"user": str((user or self.target).pk), "role": role, **extra})

    def decide(self, actor, grant_id, verb="approve"):
        self.login_as(actor)
        return self.post(f"{GRANTS}{grant_id}/{verb}/")

    def test_sensitive_role_waits_for_the_secretary(self):
        response = self.request_role()
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["status"], "pending")
        grant_id = response.json()["id"]
        self.assertEqual(self.decide(self.admin, grant_id).status_code, 403)
        self.assertEqual(self.decide(self.secretary, grant_id).json()["status"], "active")
        self.assertEqual(self.decide(self.secretary, grant_id, "reject").status_code, 400)

    def test_ordinary_role_is_active_at_once(self):
        response = self.request_role("branch_executive", branch=str(self.branch_a1.pk))
        self.assertEqual(response.json()["status"], "active")

    def test_nobody_grants_themselves_a_role(self):
        self.assertEqual(self.request_role(user=self.admin).status_code, 403)

    def test_approver_cannot_approve_their_own_grant(self):
        grant = self.grant(self.secretary, "membership_admin", status=RoleGrant.Status.PENDING)
        self.assertEqual(self.decide(self.secretary, grant.pk).status_code, 403)

    def test_approver_cannot_approve_a_grant_they_requested(self):
        grant = self.grant(
            self.target, "membership_admin", status=RoleGrant.Status.PENDING, created_by=self.secretary
        )
        self.assertEqual(self.decide(self.secretary, grant.pk).status_code, 403)

    def test_scope_must_match_the_role_level(self):
        self.assertEqual(self.request_role("branch_executive").status_code, 400)
        response = self.request_role("website_editor", branch=str(self.branch_a1.pk))
        self.assertEqual(response.status_code, 400)

    def test_duplicate_requests_are_refused(self):
        self.request_role()
        self.assertEqual(self.request_role().status_code, 400)

    def test_only_an_approver_removes_sensitive_access(self):
        grant = RoleGrant.objects.get(user=self.secretary)
        self.assertEqual(self.decide(self.admin, grant.pk, "revoke").status_code, 403)

    def test_decisions_are_audited(self):
        grant_id = self.request_role().json()["id"]
        self.decide(self.secretary, grant_id)
        self.login_as(self.secretary)
        events = self.client.get("/api/v1/audit/events/").json()["results"]
        self.assertTrue({"rolegrant.requested", "rolegrant.approved"} <= {e["action"] for e in events})

    def test_audit_trail_is_not_open_to_the_it_administrator(self):
        self.login_as(self.admin)
        self.assertEqual(self.client.get("/api/v1/audit/events/").status_code, 403)
