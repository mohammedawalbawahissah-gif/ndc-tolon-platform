"""Fields the portal screens rely on. The endpoints enforce the same rules."""

from apps.access.models import RoleGrant
from apps.core.testing import ApiTestCase

GRANTS = "/api/v1/access/grants/"
USERS = "/api/v1/accounts/users/"
ME = "/api/v1/auth/me/"


class ScreenSupportTests(ApiTestCase):
    def setUp(self):
        self.admin = self.officer("it", "it_admin")
        self.secretary = self.officer("sec", "constituency_secretary")
        self.target = self.officer("ama", phone="0241234567")
        self.pending = self.grant(
            self.target, "membership_admin", status=RoleGrant.Status.PENDING, created_by=self.admin
        )

    def get(self, actor, url):
        self.login_as(actor)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def test_me_lists_only_constituency_wide_permissions(self):
        self.assertIn("accounts.add_user", self.get(self.admin, ME)["permissions"])
        self.assertNotIn("accounts.add_user", self.get(self.secretary, ME)["permissions"])
        branch = self.officer("be", "branch_executive", branch=self.branch_a1)
        self.assertEqual(self.get(branch, ME)["permissions"], [])

    def test_temporary_password_holders_get_no_permissions(self):
        self.admin.must_change_password = True
        self.admin.save()
        self.assertEqual(self.get(self.admin, ME)["permissions"], [])

    def test_action_flags_follow_the_rules(self):
        url = f"{GRANTS}?status=pending"
        for actor, decide, revoke in ((self.admin, False, False), (self.secretary, True, True)):
            row = self.get(actor, url)["results"][0]
            self.assertEqual((row["can_decide"], row["can_revoke"]), (decide, revoke), actor.first_name)
        self.assertEqual(row["user_name"], "ama Test")
        self.assertEqual(row["requested_by_name"], "it Test")

    def test_grant_filters(self):
        rows = self.get(self.admin, f"{GRANTS}?user={self.target.pk}")["results"]
        self.assertEqual([row["id"] for row in rows], [str(self.pending.pk)])
        self.assertEqual(self.client.get(f"{GRANTS}?user=nonsense").status_code, 400)
        self.assertEqual(self.client.get(f"{GRANTS}?status=nonsense").status_code, 400)

    def test_can_manage_flag(self):
        rows = {row["id"]: row["can_manage"] for row in self.get(self.admin, USERS)["results"]}
        self.assertFalse(rows[str(self.admin.pk)])
        self.assertFalse(rows[str(self.secretary.pk)])
        self.assertFalse(rows[str(self.target.pk)])  # holds a pending sensitive grant

    def test_search_by_name_email_or_any_phone_format(self):
        for term in ("AMA", "ama@example", "024 123 4567", "+233241234567", "4123"):
            rows = self.get(self.admin, f"{USERS}?search={term.replace('+', '%2B')}")["results"]
            self.assertEqual([row["id"] for row in rows], [str(self.target.pk)], term)
