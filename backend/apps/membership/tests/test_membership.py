import csv
import os
import tempfile
from io import StringIO

from django.core.management import call_command
from django.db import connection
from django.test import override_settings

from apps.analytics.services import suppress
from apps.audit.models import AuditEvent
from apps.core.testing import ApiTestCase
from apps.membership.management.commands.import_members import COLUMNS
from apps.membership.models import Member

MEMBERS = "/api/v1/membership/members/"
EXPORT = "/api/v1/membership/export/"


class MembershipTests(ApiTestCase):
    def setUp(self):
        self.admin = self.officer("madmin", "membership_admin")
        self.secretary = self.officer("secretary", "constituency_secretary")
        self.a1 = self.officer("a1", "branch_membership", branch=self.branch_a1)
        self.b = self.officer("b", "area_membership", area=self.area_b)

    def data(self, **extra):
        return {
            "first_name": "Testfirst", "last_name": "Testlast", "sex": "female", "birth_year": 1990,
            "phone": "0240000009", "party_card_number": "TEST 001", "branch": str(self.branch_a1.pk),
            "consent_method": "paper", "consent_date": "2026-01-10", "notice_version": "v1", **extra,
        }  # fmt: skip

    def register(self, **extra):
        self.login_as(self.admin)
        response = self.post(MEMBERS, self.data(**extra))
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()

    def test_values_are_encrypted_in_the_database(self):
        self.register()
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM membership_member")
            stored = " ".join(str(v) for v in cursor.fetchone())
        for secret in ("1990", "240000009", "TEST001"):
            self.assertNotIn(secret, stored)
        member = Member.objects.get()
        self.assertEqual((member.phone, member.birth_year), ("+233240000009", 1990))

    def test_consent_and_age_are_required(self):
        self.login_as(self.admin)
        data = self.data()
        del data["consent_method"]
        self.assertIn("consent_method", self.post(MEMBERS, data).json()["fields"])
        self.assertIn("birth_year", self.post(MEMBERS, self.data(birth_year=2020)).json()["fields"])
        self.register()
        self.assertEqual(self.post(MEMBERS, self.data(phone="0240000010")).status_code, 400)  # same card

    def test_scope_masking_search_and_audit(self):
        member = self.register()
        listed = self.client.get(f"{MEMBERS}?search=0240000009").json()["results"][0]
        self.assertEqual(listed["phone_masked"], "•••• 009")
        self.assertNotIn("birth_year", listed)
        self.assertNotIn("phone", listed)
        before = AuditEvent.objects.filter(action="member.viewed").count()
        self.assertEqual(self.client.get(f"{MEMBERS}{member['id']}/").json()["birth_year"], 1990)
        self.assertEqual(AuditEvent.objects.filter(action="member.viewed").count(), before + 1)

        self.login_as(self.a1)
        self.assertEqual(self.client.get(f"{MEMBERS}{member['id']}/").status_code, 200)
        self.assertEqual(self.patch(f"{MEMBERS}{member['id']}/", {"first_name": "x"}).status_code, 403)
        self.login_as(self.b)
        self.assertEqual(self.client.get(f"{MEMBERS}{member['id']}/").status_code, 404)
        self.assertEqual(self.client.get(MEMBERS).json()["count"], 0)
        for code in ("it_admin", "constituency_executive", "communications_officer"):
            self.login_as(self.officer(code, code))
            self.assertEqual(self.client.get(MEMBERS).status_code, 403, code)

    def test_verification_changes_consent_and_removal(self):
        member = self.register()
        url = f"{MEMBERS}{member['id']}/"
        self.assertEqual(self.post(f"{url}actions/verify/").status_code, 400)  # own entry
        self.login_as(self.secretary)
        self.assertEqual(self.post(f"{url}actions/verify/").json()["verification"], "verified")
        self.login_as(self.admin)
        self.assertEqual(self.patch(url, {"last_name": "Changed"}).json()["verification"], "pending")
        self.assertEqual(self.post(f"{url}actions/withdraw-consent/").json()["activity"], "inactive")
        self.assertEqual(self.post(f"{url}actions/activate/").status_code, 400)
        response = self.post(f"{url}actions/remove-data/", {"comment": "Requested by the person"})
        self.assertEqual(response.status_code, 200, response.content)
        stored = Member.objects.get()
        self.assertEqual((stored.first_name, stored.phone, stored.party_card_number), ("Removed", "", ""))
        history = " ".join(str(h.fields) for h in stored.history.all())
        self.assertNotIn("Changed", history)

    def test_export_needs_its_own_role_and_a_reason(self):
        self.register(first_name="=1+1")
        self.assertEqual(self.post(EXPORT, {"reason": "Checking the register"}).status_code, 403)
        self.grant(self.admin, "membership_exporter")
        self.assertEqual(self.post(EXPORT, {"reason": "x"}).status_code, 400)
        response = self.post(EXPORT, {"reason": "Checking the register"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("'=1+1", response.content.decode())
        event = AuditEvent.objects.get(action="member.exported")
        self.assertEqual(event.metadata["count"], 1)

    def test_ordinary_roles_cannot_be_used_to_reach_the_register(self):
        """An IT Administrator may give ordinary roles, so none may open records."""
        self.register()
        for code, unit in (("branch_executive", {"branch": self.branch_a1}),
                           ("area_executive", {"area": self.area_a})):  # fmt: skip
            self.login_as(self.officer(code, code, **unit))
            self.assertEqual(self.client.get(MEMBERS).status_code, 403, code)
        it = self.officer("it", "it_admin")
        helper = self.officer("helper")
        self.login_as(it)
        grant = self.post(
            "/api/v1/access/grants/",
            {"user": str(helper.pk), "role": "branch_membership", "branch": str(self.branch_a1.pk)},
        )
        self.assertEqual(grant.status_code, 201, grant.content)
        self.assertEqual(grant.json()["status"], "pending")
        self.login_as(helper)
        self.assertEqual(self.client.get(MEMBERS).status_code, 403)

    def test_no_unprotected_role_holds_membership_records(self):
        from apps.access.roles import ROLES

        for code, (_, _, sensitive, perms) in ROLES.items():
            records = [p for p in perms if p.startswith("membership.") and "totals" not in p]
            self.assertFalse(records and not sensitive, code)

    @override_settings(MEMBERSHIP_MODE="off")
    def test_switched_off(self):
        self.login_as(self.admin)
        self.assertEqual(self.client.get(MEMBERS).status_code, 403)
        self.assertEqual(self.post(MEMBERS, self.data()).status_code, 403)
        self.assertEqual(self.post(EXPORT, {"reason": "Checking the register"}).status_code, 403)

    def test_import_is_a_dry_run_unless_applied(self):
        row = {**{c: "" for c in COLUMNS}, **{k: v for k, v in self.data().items() if k in COLUMNS},
               "branch_slug": "a1"}  # fmt: skip
        handle, path = tempfile.mkstemp(suffix=".csv")
        with os.fdopen(handle, "w", newline="") as file:
            writer = csv.DictWriter(file, COLUMNS)
            writer.writeheader()
            writer.writerow(row)
        args = ("import_members", path, "--officer", "madmin@example.test")
        call_command(*args, stdout=StringIO())
        self.assertEqual(Member.objects.count(), 0)
        call_command(*args, "--apply", stdout=StringIO())
        self.assertEqual(Member.objects.count(), 1)
        out = StringIO()
        call_command(*args, "--apply", stdout=out)  # duplicate
        self.assertIn("Nothing was saved", out.getvalue())
        self.assertNotIn("240000009", out.getvalue())
        os.unlink(path)

    def test_retention_does_nothing_without_an_approved_period(self):
        self.register()
        out = StringIO()
        call_command("apply_retention", "--apply", stdout=out)
        self.assertIn("Nothing to do", out.getvalue())

    def test_small_counts_are_hidden(self):
        rows = suppress([("a", 3), ("b", 40), ("c", 25), ("d", 0)])
        self.assertEqual(rows, [["a", "fewer than 10"], ["b", 40], ["c", "not shown"], ["d", 0]])

    def test_dashboard_and_exports(self):
        self.register()
        summary = self.client.get("/api/v1/analytics/summary/").json()
        self.assertIn("members_branch", [s["key"] for s in summary])
        self.assertNotIn("reports", [s["key"] for s in summary])
        self.assertEqual(self.client.get("/api/v1/analytics/export/excel/").content[:2], b"PK")
        self.login_as(self.secretary)
        self.assertEqual(self.client.get("/api/v1/analytics/export/pdf/").content[:5], b"%PDF-")
        self.login_as(self.a1)
        self.assertEqual(self.client.get("/api/v1/analytics/summary/").status_code, 403)

    def test_page_counts_store_nothing_about_visitors(self):
        self.client.logout()
        for _ in range(2):
            self.assertEqual(
                self.post("/api/v1/public/page-view/", {"section": "home", "language": "en"}).status_code, 204
            )
        bad = {"section": "/en/secret", "language": "en"}
        self.assertEqual(self.post("/api/v1/public/page-view/", bad).status_code, 400)
        from apps.analytics.models import PageView

        self.assertEqual(PageView.objects.get().views, 2)
