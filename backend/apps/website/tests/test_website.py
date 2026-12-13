import io
import tempfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from PIL import Image

from apps.contact.models import Enquiry
from apps.core.testing import ApiTestCase
from apps.events.models import EventRegistration
from apps.media_library.models import MediaAsset
from apps.notifications.models import Notification
from apps.organization.models import Position

PUBS = "/api/v1/content/publications/"


def jpeg_with_location() -> SimpleUploadedFile:
    image = Image.new("RGB", (40, 30), "green")
    exif = Image.Exif()
    exif[0x010F] = "Secret camera"
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", exif=exif)
    return SimpleUploadedFile("holiday.jpg", buffer.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class WebsiteTests(ApiTestCase):
    def setUp(self):
        self.editor = self.officer("editor", "website_editor")
        self.secretary = self.officer("secretary", "constituency_secretary")
        self.comms = self.officer("comms", "communications_officer")

    def draft(self, title="Test headline"):
        self.login_as(self.editor)
        created = self.post(PUBS, {"type": "news", "title": title})
        self.assertEqual(created.status_code, 201, created.content)
        url = f"{PUBS}{created.json()['id']}/"
        response = self.client.put(
            f"{url}translations/en/",
            {"title": title, "body": "Test body."},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        return url, created.json()["slug"]

    def public_titles(self, lang="en"):
        self.client.logout()
        return [
            r["title"] for r in self.client.get(f"/api/v1/public/publications/?lang={lang}").json()["results"]
        ]

    def publish(self, url):
        self.login_as(self.editor)
        self.assertEqual(self.post(f"{url}translations/en/submit/").status_code, 200)
        self.login_as(self.secretary)
        self.assertEqual(self.post(f"{url}translations/en/approve/").status_code, 200)
        response = self.post(f"{url}actions/publish/")
        self.assertEqual(response.status_code, 200, response.content)

    def test_only_approved_and_published_wording_is_public(self):
        url, slug = self.draft()
        self.assertEqual(self.public_titles(), [])
        self.assertEqual(self.client.get(f"/api/v1/public/publications/{slug}/").status_code, 404)

        self.login_as(self.editor)
        self.post(f"{url}translations/en/submit/")
        self.assertEqual(self.post(f"{url}translations/en/approve/").status_code, 403)
        self.assertEqual(self.post(f"{url}actions/publish/").status_code, 403)
        self.assertTrue(Notification.objects.filter(user=self.secretary).exists())

        self.login_as(self.secretary)
        self.assertEqual(self.post(f"{url}actions/publish/").status_code, 400)  # not approved yet
        self.post(f"{url}translations/en/approve/")
        self.assertEqual(self.post(f"{url}actions/publish/").status_code, 200)
        self.assertEqual(self.public_titles(), ["Test headline"])
        article = self.client.get(f"/api/v1/public/publications/{slug}/?lang=dag").json()
        self.assertEqual((article["language"], article["is_fallback"]), ("en", True))

        # Editing published wording takes it offline until it is approved again.
        self.login_as(self.editor)
        self.client.put(
            f"{url}translations/en/", {"title": "Changed", "body": "x"}, content_type="application/json"
        )
        self.assertEqual(self.public_titles(), [])

    def test_a_future_date_does_not_hide_a_published_item(self):
        url, _ = self.draft()
        self.login_as(self.editor)
        later = (timezone.now() + timedelta(days=2)).isoformat()
        self.assertEqual(self.patch(url, {"publish_at": later}).status_code, 200)
        self.publish(url)
        self.assertEqual(self.public_titles(), ["Test headline"])

    def test_an_approver_can_edit_a_live_item_and_it_stays_live(self):
        url, _ = self.draft()
        self.login_as(self.editor)
        self.publish(url)
        self.login_as(self.secretary)
        self.assertEqual(self.patch(url, {"title": "New working title"}).status_code, 200)
        response = self.client.put(
            f"{url}translations/en/", {"title": "Corrected", "body": "x"}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.public_titles(), ["Corrected"])

    def test_a_writer_cannot_approve_their_own_wording(self):
        both = self.officer("both", "website_editor")
        self.grant(both, "constituency_secretary")
        self.login_as(both)
        url = f"{PUBS}{self.post(PUBS, {'type': 'news', 'title': 'Mine'}).json()['id']}/"
        self.client.put(
            f"{url}translations/en/", {"title": "M", "body": "x"}, content_type="application/json"
        )
        self.post(f"{url}translations/en/submit/")
        self.assertEqual(self.post(f"{url}translations/en/approve/").status_code, 403)

    def test_content_is_closed_to_unrelated_officers(self):
        url, _ = self.draft()
        self.login_as(self.officer("branch", "branch_executive", branch=self.branch_a1))
        self.assertEqual(self.client.get(PUBS).status_code, 403)
        self.assertEqual(self.post(PUBS, {"type": "news", "title": "x"}).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_photos_are_private_until_published_and_lose_camera_data(self):
        self.login_as(self.comms)
        response = self.client.post(
            "/api/v1/media/assets/", {"title": "Photo", "upload": jpeg_with_location()}
        )
        self.assertEqual(response.status_code, 201, response.content)
        asset = MediaAsset.objects.get()
        with asset.file.open("rb") as handle:
            self.assertEqual(len(Image.open(handle).getexif()), 0)
        self.assertNotIn("holiday", asset.file.name)
        self.client.logout()
        self.assertEqual(self.client.get(f"/api/v1/public/files/{asset.pk}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/media/assets/{asset.pk}/file/").status_code, 403)
        self.login_as(self.comms)
        self.assertEqual(self.post(f"/api/v1/media/assets/{asset.pk}/actions/publish/").status_code, 200)
        self.client.logout()
        self.assertEqual(self.client.get(f"/api/v1/public/files/{asset.pk}/").status_code, 200)

    def test_a_file_pretending_to_be_a_photo_is_refused(self):
        self.login_as(self.comms)
        fake = SimpleUploadedFile("x.jpg", b"<script>alert(1)</script>", content_type="image/jpeg")
        response = self.client.post("/api/v1/media/assets/", {"title": "x", "upload": fake})
        self.assertEqual(response.status_code, 400)
        self.assertIn("upload", response.json()["fields"])

    def test_enquiry(self):
        url = "/api/v1/public/enquiries/"
        data = {"kind": "enquiry", "category": "general", "name": "Test Visitor", "message": "Hello"}
        self.assertEqual(self.post(url, {**data, "consent": True}).status_code, 400)  # no way to reply
        self.assertEqual(self.post(url, {**data, "consent": False, "phone": "024"}).status_code, 400)
        trap = {**data, "consent": True, "phone": "0240000000", "website": "spam"}
        self.assertEqual(self.post(url, trap).status_code, 201)
        self.assertEqual(Enquiry.objects.count(), 0)
        self.assertEqual(self.post(url, {**data, "consent": True, "phone": "0240000000"}).status_code, 201)
        self.assertEqual(Enquiry.objects.count(), 1)

        self.login_as(self.editor)
        self.assertEqual(self.client.get("/api/v1/contact/enquiries/").status_code, 403)
        self.login_as(self.comms)
        enquiry = self.client.get("/api/v1/contact/enquiries/").json()["results"][0]
        response = self.patch(
            f"/api/v1/contact/enquiries/{enquiry['id']}/", {"status": "resolved", "name": "X"}
        )
        self.assertEqual(response.json()["status"], "resolved")
        self.assertEqual(response.json()["name"], "Test Visitor")

    def test_event_registration(self):
        self.login_as(self.comms)
        start = (timezone.now() + timedelta(days=3)).isoformat()
        created = self.post(
            "/api/v1/events/events/",
            {"title": "Test rally", "starts_at": start, "venue": "Test hall",
             "registration_enabled": True, "capacity": 1},
        ).json()  # fmt: skip
        url = f"/api/v1/events/events/{created['id']}/"
        self.client.put(
            f"{url}translations/en/",
            {"title": "Test rally", "description": "x"},
            content_type="application/json",
        )
        self.post(f"{url}translations/en/submit/")
        self.assertEqual(self.post(f"{url}translations/en/approve/").status_code, 200)
        self.assertEqual(self.post(f"{url}actions/publish/").status_code, 200)

        self.client.logout()
        register = f"/api/v1/public/events/{created['slug']}/register/"
        body = {"full_name": "Test Person", "phone": "0240000001", "consent": True}
        self.assertEqual(self.post(register, body).status_code, 201)
        self.assertEqual(EventRegistration.objects.get().phone, "+233240000001")
        self.assertEqual(self.post(register, {**body, "phone": "0240000002"}).status_code, 400)  # full
        self.assertEqual(self.client.get("/api/v1/events/registrations/").status_code, 403)

    def test_leader_profile_shows_only_current_published_office_holders(self):
        position = Position.objects.create(title="Test Branch Officer", level="branch")
        self.login_as(self.editor)
        leader = self.post(
            "/api/v1/leadership/leaders/",
            {"full_name": "Test Executive", "public_phone": "0240000000", "public_email": "t@example.org"},
        ).json()
        office = self.post(
            "/api/v1/leadership/assignments/",
            {"leader": leader["id"], "position": str(position.pk), "branch": str(self.branch_a1.pk)},
        ).json()
        url = f"/api/v1/leadership/leaders/{leader['id']}/"
        self.client.put(
            f"{url}translations/en/", {"biography": "Test biography."}, content_type="application/json"
        )
        profile = f"/api/v1/public/leaders/{leader['id']}/"
        self.client.logout()
        self.assertEqual(self.client.get(profile).status_code, 404)  # not published

        self.login_as(self.secretary)
        self.post(f"{url}actions/publish/")
        self.client.logout()
        data = self.client.get(profile).json()
        self.assertEqual(data["public_phone"], "0240000000")
        self.assertEqual(data["public_email"], "t@example.org")
        self.assertEqual(data["biography"], "")  # wording not approved yet
        self.assertEqual(data["offices"][0]["unit_slug"], self.branch_a1.slug)
        self.assertEqual(data["offices"][0]["area"], self.branch_a1.electoral_area.name)

        self.login_as(self.editor)
        self.post(f"{url}translations/en/submit/")
        self.login_as(self.secretary)
        self.post(f"{url}translations/en/approve/")
        self.client.logout()
        self.assertEqual(self.client.get(profile).json()["biography"], "Test biography.")

        self.login_as(self.editor)
        yesterday = (timezone.localdate() - timedelta(days=1)).isoformat()
        ended = self.client.patch(
            f"/api/v1/leadership/assignments/{office['id']}/",
            {"ends_on": yesterday},
            content_type="application/json",
        )
        self.assertEqual(ended.status_code, 200, ended.content)
        self.client.logout()
        self.assertEqual(self.client.get(profile).status_code, 404)

    def test_public_leaders_and_structure_hide_unpublished_and_unverified(self):
        self.branch_a1.latitude, self.branch_a1.longitude = "9.4", "-0.9"
        self.branch_a1.save()
        branch = self.client.get("/api/v1/public/structure/branches/a1/").json()
        self.assertIsNone(branch["latitude"])

        position = Position.objects.create(title="Test Officer", level="constituency")
        self.login_as(self.editor)
        leader = self.post("/api/v1/leadership/leaders/", {"full_name": "Test Leader"}).json()
        self.post("/api/v1/leadership/assignments/", {"leader": leader["id"], "position": str(position.pk)})
        self.client.logout()
        self.assertEqual(self.client.get("/api/v1/public/leaders/").json(), [])
        self.login_as(self.secretary)
        self.post(f"/api/v1/leadership/leaders/{leader['id']}/actions/publish/")
        self.client.logout()
        self.assertEqual(self.client.get("/api/v1/public/leaders/").json()[0]["full_name"], "Test Leader")
