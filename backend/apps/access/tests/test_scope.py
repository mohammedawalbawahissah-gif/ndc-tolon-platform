from datetime import timedelta

from django.utils import timezone

from apps.access.models import RoleGrant
from apps.core.testing import ApiTestCase

BRANCHES = "/api/v1/organization/branches/"
AREAS = "/api/v1/organization/areas/"


class ScopeTests(ApiTestCase):
    def names(self, url=BRANCHES):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, response.content)
        return {row["slug"] for row in response.json()["results"]}

    def test_anonymous_is_refused(self):
        self.assertEqual(self.client.get(BRANCHES).status_code, 403)

    def test_officer_without_a_role_is_refused(self):
        self.login_as(self.officer("nobody"))
        self.assertEqual(self.client.get(BRANCHES).status_code, 403)

    def test_branch_executive_sees_only_own_branch_and_404s_elsewhere(self):
        self.login_as(self.officer("be", "branch_executive", branch=self.branch_a1))
        self.assertEqual(self.names(), {"a1"})
        self.assertEqual(self.client.get(f"{BRANCHES}{self.branch_a2.pk}/").status_code, 404)
        self.assertEqual(self.client.get(AREAS).status_code, 403)

    def test_area_executive_sees_own_area_only(self):
        self.login_as(self.officer("ae", "area_executive", area=self.area_a))
        self.assertEqual(self.names(), {"a1", "a2"})
        self.assertEqual(self.names(AREAS), {"a"})
        self.assertEqual(self.client.get(f"{AREAS}{self.area_b.pk}/").status_code, 404)

    def test_constituency_role_sees_everything(self):
        self.login_as(self.officer("sec", "constituency_secretary"))
        self.assertEqual(self.names(), {"a1", "a2", "b1"})

    def test_two_grants_add_their_scopes(self):
        user = self.officer("two", "branch_executive", branch=self.branch_a1)
        self.grant(user, "branch_executive", branch=self.branch_b1)
        self.login_as(user)
        self.assertEqual(self.names(), {"a1", "b1"})

    def test_permission_from_one_grant_does_not_borrow_scope_from_another(self):
        # Constituency-wide grant without view_electoralarea + area grant with it.
        user = self.officer("mix", "area_executive", area=self.area_a)
        role = self.grant(user, "website_editor").role
        role.permissions.remove(*role.permissions.filter(codename="view_electoralarea"))
        self.login_as(user)
        self.assertEqual(self.names(AREAS), {"a"})

    def test_expired_future_pending_and_revoked_grants_give_nothing(self):
        now = timezone.now()
        cases = {
            "expired": {"ends_at": now - timedelta(minutes=1)},
            "future": {"starts_at": now + timedelta(days=1)},
            "pending": {"status": RoleGrant.Status.PENDING},
            "revoked": {"status": RoleGrant.Status.REVOKED},
            "rejected": {"status": RoleGrant.Status.REJECTED},
        }
        for name, extra in cases.items():
            with self.subTest(name):
                user = self.officer(name)
                self.grant(user, "branch_executive", branch=self.branch_a1, **extra)
                self.login_as(user)
                self.assertEqual(self.client.get(BRANCHES).status_code, 403)

    def test_deactivated_officer_loses_access_immediately(self):
        user = self.officer("gone", "constituency_secretary")
        self.login_as(user)
        user.is_active = False
        user.save()
        self.assertEqual(self.client.get(BRANCHES).status_code, 403)

    def test_only_constituency_writers_can_change_the_structure(self):
        data = {"name": "New Test Branch", "slug": "new", "electoral_area": str(self.area_a.pk)}
        self.login_as(self.officer("ae", "area_executive", area=self.area_a))
        self.assertEqual(self.post(BRANCHES, data).status_code, 403)
        self.assertEqual(self.patch(f"{BRANCHES}{self.branch_a1.pk}/", {"name": "x"}).status_code, 403)

        self.login_as(self.officer("it", "it_admin"))
        self.assertEqual(self.post(BRANCHES, data).status_code, 201)
        self.assertEqual(self.client.delete(f"{BRANCHES}{self.branch_a1.pk}/").status_code, 405)

    def test_coordinates_must_come_as_a_pair(self):
        self.login_as(self.officer("it", "it_admin"))
        url = f"{BRANCHES}{self.branch_a1.pk}/"
        self.assertEqual(self.patch(url, {"latitude": "9.4"}).status_code, 400)
        self.assertEqual(self.patch(url, {"coordinates_verified": True}).status_code, 400)

    def test_duplicate_name_is_a_validation_error_not_a_crash(self):
        self.login_as(self.officer("it", "it_admin"))
        data = {"name": "test branch a1", "slug": "dup", "electoral_area": str(self.area_a.pk)}
        self.assertEqual(self.post(BRANCHES, data).status_code, 400)
