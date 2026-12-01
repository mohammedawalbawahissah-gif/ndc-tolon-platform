import io
import zipfile

from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from apps.leadership.models import LeaderProfile
from apps.media_library.models import Album, MediaAsset

from .test_import_branch_executives import ImportBranchExecutivesTests as Base


class ImportBranchPhotosTests(TestCase):
    workbook = Base.workbook
    run_import = Base.run_import

    def setUp(self):
        Base.setUp(self)
        media = override_settings(MEDIA_ROOT=self.folder / "media")
        media.enable()
        self.addCleanup(media.disable)

    def archive(self, name="Test Chair"):
        picture = io.BytesIO()
        Image.new("RGB", (40, 50), "grey").save(picture, "JPEG")
        path = self.folder / "photos.zip"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr(
                "manifest.csv", f"BRANCH CODE,POSITION,NAME,FILE\nM990101A,Chairman,{name},a.jpg\n"
            )
            archive.writestr("a.jpg", picture.getvalue())
        return str(path)

    def attach(self, *args):
        out = io.StringIO()
        call_command("import_branch_photos", *args, stdout=out)
        return out.getvalue()

    def test_photo_stays_private_until_the_profile_is_published(self):
        book = self.workbook(area_name="Test Area")
        self.run_import(book)
        self.attach(self.archive())
        asset = MediaAsset.objects.get()
        self.assertFalse(asset.is_public)
        self.assertFalse(asset.album.is_public)
        self.assertEqual(self.client.get(f"/api/v1/public/files/{asset.pk}/").status_code, 404)
        self.run_import(book, "--publish")
        asset.refresh_from_db()
        self.assertTrue(asset.is_public)
        rows = self.client.get("/api/v1/public/leaders/?level=branch").json()
        self.assertEqual(sum(bool(row["photo_url"]) for row in rows), 1)
        self.assertEqual(self.client.get("/api/v1/public/gallery/").json()["items"], [])

    def test_gallery_never_lists_portraits_even_if_the_album_is_switched_on(self):
        book = self.workbook(area_name="Test Area")
        self.run_import(book, "--publish")
        self.attach(self.archive())
        MediaAsset.objects.update(is_public=True)
        Album.objects.update(is_public=True)
        gallery = self.client.get("/api/v1/public/gallery/").json()
        self.assertEqual(gallery["items"], [])
        self.assertEqual(gallery["albums"], [])

    def test_running_again_adds_nothing(self):
        self.run_import(self.workbook())
        self.attach(self.archive())
        self.assertIn("1 already had one", self.attach(self.archive()))
        self.assertEqual(MediaAsset.objects.count(), 1)

    def test_corrected_name_still_matches_and_dry_run_saves_nothing(self):
        self.run_import(self.workbook(chair="Corrected Name"))
        self.assertIn("1 photos would be added", self.attach(self.archive(), "--dry-run"))
        self.assertEqual(MediaAsset.objects.count(), 0)
        self.assertFalse(LeaderProfile.objects.filter(photo__isnull=False).exists())
