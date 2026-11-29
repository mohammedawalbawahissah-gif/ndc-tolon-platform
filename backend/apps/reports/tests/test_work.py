import tempfile
from datetime import timedelta
from io import StringIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone

from apps.core.testing import ApiTestCase
from apps.notifications.models import Notification

REPORTS = "/api/v1/work/reports/"
DOCS = "/api/v1/work/documents/"
TASKS = "/api/v1/work/tasks/"
NOTICES = "/api/v1/work/notices/"


def pdf(name="minutes.pdf"):
    return SimpleUploadedFile(name, b"%PDF-1.4 test", content_type="application/pdf")


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class WorkTests(ApiTestCase):
    def setUp(self):
        self.a1 = self.officer("a1", "branch_executive", branch=self.branch_a1)
        self.a2 = self.officer("a2", "branch_executive", branch=self.branch_a2)
        self.area_a_exec = self.officer("area", "area_executive", area=self.area_a)
        self.area_b_exec = self.officer("areab", "area_executive", area=self.area_b)
        self.secretary = self.officer("secretary", "constituency_secretary")

    def new_report(self, user, branch):
        self.login_as(user)
        return self.post(
            REPORTS,
            {"branch": str(branch.pk), "period": "2026-10-15", "title": "Test report", "activities": "x"},
        )

    def ids(self, url):
        return [r["id"] for r in self.client.get(url).json()["results"]]

    def test_report_scope_and_review(self):
        created = self.new_report(self.a1, self.branch_a1)
        self.assertEqual(created.status_code, 201, created.content)
        report = created.json()
        self.assertEqual(report["period"], "2026-10-01")
        url = f"{REPORTS}{report['id']}/"
        self.assertEqual(self.new_report(self.a1, self.branch_a2).status_code, 403)
        self.assertEqual(self.new_report(self.a1, self.branch_a1).status_code, 400)  # one per month

        self.login_as(self.a2)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.login_as(self.area_b_exec)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.login_as(self.area_a_exec)
        self.assertEqual(self.client.get(url).status_code, 200)

        self.login_as(self.a1)
        self.assertEqual(self.post(f"{url}actions/approve/").status_code, 403)
        self.assertEqual(self.post(f"{url}actions/submit/").status_code, 200)
        self.assertEqual(self.patch(url, {"title": "Changed"}).status_code, 400)
        self.assertTrue(Notification.objects.filter(user=self.secretary).exists())

        self.login_as(self.secretary)
        self.assertEqual(self.post(f"{url}actions/request-revision/").status_code, 400)  # needs a reason
        self.assertEqual(
            self.post(f"{url}actions/request-revision/", {"comment": "Add detail"}).status_code, 200
        )
        self.login_as(self.a1)
        self.assertEqual(self.patch(url, {"title": "Changed"}).status_code, 200)
        self.post(f"{url}actions/submit/")
        self.login_as(self.secretary)
        self.assertEqual(self.post(f"{url}actions/approve/").json()["status"], "approved")
        self.assertEqual(len(self.client.get(f"{url}history/").json()), 4)

    def test_documents(self):
        self.login_as(self.secretary)
        data = {"title": "Secret", "category": "minutes", "confidentiality": "restricted",
                "branch": str(self.branch_a1.pk), "file": pdf()}  # fmt: skip
        secret = self.client.post(DOCS, data)
        self.assertEqual(secret.status_code, 201, secret.content)
        secret_url = f"{DOCS}{secret.json()['id']}/"

        self.login_as(self.a1)
        plain = self.client.post(
            DOCS, {"title": "Plain", "category": "letter", "branch": str(self.branch_a1.pk), "file": pdf()}
        ).json()
        self.assertEqual(self.ids(DOCS), [plain["id"]])
        self.assertEqual(self.client.get(f"{secret_url}versions/1/download/").status_code, 404)
        download = self.client.get(f"{DOCS}{plain['id']}/versions/1/download/")
        self.assertEqual(download.status_code, 200)
        self.assertIn("attachment", download["Content-Disposition"])
        self.assertEqual(self.client.post(f"{DOCS}{plain['id']}/versions/", {"file": pdf()}).status_code, 403)

        self.login_as(self.a2)
        self.assertEqual(self.client.get(f"{DOCS}{plain['id']}/versions/1/download/").status_code, 404)

        self.login_as(self.secretary)
        self.assertEqual(len(self.ids(DOCS)), 2)
        self.assertEqual(self.client.post(f"{secret_url}versions/", {"file": pdf()}).status_code, 201)
        bad = SimpleUploadedFile("x.pdf", b"MZ program")
        response = self.client.post(DOCS, {"title": "x", "category": "other", "file": bad})
        self.assertEqual(response.status_code, 400)
        exe = SimpleUploadedFile("x.exe", b"%PDF-")
        self.assertEqual(self.client.post(f"{secret_url}versions/", {"file": exe}).status_code, 400)

    def test_tasks(self):
        self.login_as(self.area_a_exec)
        data = {"title": "Test task", "assignee": str(self.a1.pk), "branch": str(self.branch_a1.pk),
                "due_date": str(timezone.localdate())}  # fmt: skip
        task = self.post(TASKS, data)
        self.assertEqual(task.status_code, 201, task.content)
        url = f"{TASKS}{task.json()['id']}/"
        self.assertEqual(self.post(TASKS, {**data, "branch": str(self.branch_b1.pk)}).status_code, 403)

        self.login_as(self.a1)
        self.assertEqual(self.patch(url, {"title": "x"}).status_code, 403)
        self.assertEqual(self.post(f"{url}notes/", {"note": "Started"}).status_code, 201)
        self.assertEqual(self.post(f"{url}actions/complete/").json()["status"], "done")
        self.login_as(self.a2)
        self.assertEqual(self.client.get(url).status_code, 404)

        call_command("send_reminders", stdout=StringIO())
        count = Notification.objects.count()
        call_command("send_reminders", stdout=StringIO())
        self.assertEqual(Notification.objects.count(), count)

    def test_a_viewer_in_scope_cannot_move_someone_elses_task(self):
        self.login_as(self.secretary)
        task = self.post(
            TASKS, {"title": "t", "assignee": str(self.area_a_exec.pk), "branch": str(self.branch_a1.pk)}
        ).json()
        self.login_as(self.a1)
        self.assertEqual(self.client.get(f"{TASKS}{task['id']}/").json()["actions"], [])
        self.assertEqual(self.post(f"{TASKS}{task['id']}/actions/complete/").status_code, 403)

    def test_notices_reach_only_their_audience(self):
        self.login_as(self.secretary)
        notice = self.post(NOTICES, {"title": "For A1", "body": "x", "branch": str(self.branch_a1.pk)}).json()
        wide = self.post(NOTICES, {"title": "For all", "body": "x"}).json()
        self.login_as(self.a1)
        self.assertEqual(self.ids(NOTICES), [])  # drafts
        self.login_as(self.secretary)
        for item in (notice, wide):
            self.assertEqual(self.post(f"{NOTICES}{item['id']}/actions/send/").status_code, 200)
        self.login_as(self.a1)
        self.assertEqual(sorted(self.ids(NOTICES)), sorted([notice["id"], wide["id"]]))
        self.login_as(self.a2)
        self.assertEqual(self.ids(NOTICES), [wide["id"]])
        self.assertFalse(Notification.objects.filter(user=self.a2, title__contains="For A1").exists())
        self.login_as(self.area_a_exec)
        self.assertIn(notice["id"], self.ids(NOTICES))
        self.login_as(self.area_b_exec)
        self.assertEqual(self.ids(NOTICES), [wide["id"]])

    def test_meetings(self):
        self.login_as(self.a1)
        past = (timezone.now() - timedelta(days=1)).isoformat()
        data = {"title": "Test meeting", "starts_at": past, "venue": "x"}
        self.assertEqual(self.post("/api/v1/work/meetings/", data).status_code, 403)  # constituency-wide
        meeting = self.post("/api/v1/work/meetings/", {**data, "branch": str(self.branch_a1.pk)}).json()
        response = self.post(f"/api/v1/work/meetings/{meeting['id']}/actions/held/")
        self.assertEqual(response.json()["status"], "held")

    def test_notifications_are_private(self):
        mine = Notification.objects.create(user=self.a1, title="Mine")
        self.login_as(self.a2)
        self.assertEqual(self.client.get("/api/v1/notifications/").json()["count"], 0)
        self.assertEqual(self.post(f"/api/v1/notifications/{mine.pk}/read/").status_code, 404)

    def test_wide_notices_notify_branch_officers_and_oversized_uploads_are_refused(self):
        self.login_as(self.secretary)
        notice = self.post(NOTICES, {"title": "Everyone", "body": "x"}).json()
        self.post(f"{NOTICES}{notice['id']}/actions/send/")
        self.assertTrue(Notification.objects.filter(user=self.a2, title="Notice: Everyone").exists())
        big = SimpleUploadedFile("big.pdf", b"%PDF-" + b"0" * (12 * 1024 * 1024))
        response = self.client.post(DOCS, {"title": "x", "category": "other", "file": big})
        self.assertEqual(response.status_code, 413)
