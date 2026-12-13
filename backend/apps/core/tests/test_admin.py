import io

from django.apps import apps
from django.contrib import admin
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import path, reverse
from PIL import Image

from apps.accounts.models import User
from apps.audit.models import AuditEvent
from apps.documents.models import Document, DocumentVersion
from apps.leadership.models import LeaderAssignment, LeaderProfile
from apps.media_library.models import MediaAsset
from apps.membership.models import Member
from apps.organization.models import Branch, Constituency, ElectoralArea, Position

urlpatterns = [path("django-admin/", admin.site.urls)]

LOCAL = [m for c in apps.get_app_configs() if c.name.startswith("apps.") for m in c.get_models()]
PASSWORD = "a-long-test-password-1"


def url(model, page, *args):
    return reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_{page}", args=args)


@override_settings(ROOT_URLCONF=__name__)
class AdminTests(TestCase):
    def setUp(self):
        self.boss = User.objects.create_superuser(email="boss@example.org", password=PASSWORD)
        self.client.force_login(self.boss)

    def test_every_table_is_listed_and_opens(self):
        for model in LOCAL:
            with self.subTest(model=model.__name__):
                self.assertIn(model, admin.site._registry)
                self.assertEqual(self.client.get(url(model, "changelist") + "?q=a").status_code, 200)
                self.assertIn(self.client.get(url(model, "add")).status_code, (200, 403))

    def test_additions_are_audited(self):
        response = self.client.post(url(Constituency, "add"), {"name": "Test", "slug": "test"})
        self.assertEqual(response.status_code, 302)
        unit = Constituency.objects.get()
        self.assertEqual(unit.created_by, self.boss)
        self.assertTrue(AuditEvent.objects.filter(action="admin.added", target_id=str(unit.pk)).exists())

    def test_officer_can_be_added_with_a_phone_number(self):
        data = {"phone": "0241234567", "usable_password": "true", "password1": PASSWORD,
                "password2": PASSWORD}  # fmt: skip
        self.assertEqual(self.client.post(url(User, "add"), data).status_code, 302)
        officer = User.objects.get(phone="+233241234567")
        self.assertTrue(officer.check_password(PASSWORD))
        self.assertEqual(self.client.get(url(User, "change", officer.pk)).status_code, 200)

    def test_audit_log_cannot_be_edited_or_deleted(self):
        event = AuditEvent.objects.create(action="test")
        self.assertEqual(self.client.get(url(AuditEvent, "add")).status_code, 403)
        self.assertEqual(self.client.get(url(AuditEvent, "delete", event.pk)).status_code, 403)

    def test_uploaded_photo_is_re_encoded(self):
        data = io.BytesIO()
        Image.new("RGB", (3000, 100)).save(data, "JPEG")
        upload = SimpleUploadedFile("holiday.jpg", data.getvalue(), "image/jpeg")
        with self.settings(MEDIA_ROOT=self._media()):
            response = self.client.post(
                url(MediaAsset, "add"), {"kind": "image", "title": "Test", "file": upload}
            )
            self.assertEqual(response.status_code, 302)
        asset = MediaAsset.objects.get()
        self.assertEqual(asset.width, 2400)
        self.assertNotIn("holiday", asset.file.name)

    def _media(self):
        import tempfile

        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        return folder.name

    def test_document_versions_are_numbered_and_checked(self):
        document = Document.objects.create(title="Minutes", category="minutes")
        with self.settings(MEDIA_ROOT=self._media()):
            for name, content, status in (("a.pdf", b"%PDF-1", 302), ("b.pdf", b"not a pdf", 200),
                                          ("c.pdf", b"%PDF-2", 302)):  # fmt: skip
                upload = SimpleUploadedFile(name, content)
                data = {"document": document.pk, "file": upload}
                self.assertEqual(self.client.post(url(DocumentVersion, "add"), data).status_code, status)
        self.assertEqual([v.number for v in document.versions.all()], [2, 1])

    def test_leader_office_must_match_its_level(self):
        leader = LeaderProfile.objects.create(full_name="Test Person")
        position = Position.objects.create(title="Branch Chair", level="branch")
        data = {"leader": leader.pk, "position": position.pk}
        response = self.client.post(url(LeaderAssignment, "add"), data)
        self.assertContains(response, "This position is held at Branch level.")

    def member_data(self):
        area = ElectoralArea.objects.create(
            name="A", slug="a", constituency=Constituency.objects.create(name="C", slug="c")
        )
        branch = Branch.objects.create(name="B", slug="b", electoral_area=area)
        return {"branch": branch.pk, "first_name": "Test", "last_name": "Person", "sex": "male",
                "birth_year": 1990, "phone": "0241234567", "verification": "pending",
                "activity": "active"}  # fmt: skip

    @override_settings(MEMBERSHIP_MODE="test")
    def test_member_details_are_encrypted(self):
        response = self.client.post(url(Member, "add"), self.member_data())
        self.assertEqual(response.status_code, 302)
        member = Member.objects.get()
        self.assertEqual(member.phone, "+233241234567")
        self.assertNotIn("233241234567", member.phone_enc)
        self.assertContains(self.client.get(url(Member, "change", member.pk)), "+233241234567")

    @override_settings(MEMBERSHIP_MODE="off")
    def test_members_cannot_be_added_while_membership_is_off(self):
        self.assertEqual(self.client.get(url(Member, "add")).status_code, 403)
