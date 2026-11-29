import io
import shutil
import tempfile
from pathlib import Path

import openpyxl
from django.core.management import call_command
from django.test import TestCase, override_settings
from PIL import Image

from apps.leadership.models import LeaderAssignment, LeaderProfile

ID_NUMBER = "C999999999"
PHONE = 240000000


class ImportExecutivesTests(TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        media = override_settings(MEDIA_ROOT=self.folder / "media")
        media.enable()
        self.addCleanup(media.disable)
        book = openpyxl.Workbook()
        for row in [
            ["TEST LIST"],
            ["S/N", "NAME", "POSITION", "PARTY ID", "CONTACT"],
            [1, "TEST CHAIR PERSON", "CHAIRMAN", ID_NUMBER, PHONE],
            [2, "TEST SECRETARY", "SECRETARY", ID_NUMBER, PHONE],
            [3, None, None],
        ]:
            book.active.append(row)
        self.sheet = self.folder / "list.xlsx"
        book.save(self.sheet)
        self.bio = self.folder / "bio.txt"
        self.bio.write_text("A test biography.", encoding="utf-8")
        self.photo = self.folder / "photo.jpg"
        Image.new("RGB", (40, 50), "grey").save(self.photo)

    def run_import(self, *args):
        out = io.StringIO()
        call_command("import_executives", str(self.sheet), *args, stdout=out)
        return out.getvalue()

    def details(self):
        return ["--secretary-photo", str(self.photo), "--secretary-bio", str(self.bio)]

    def test_drafts_are_not_public(self):
        self.run_import(*self.details())
        self.assertEqual(LeaderProfile.objects.filter(status="draft").count(), 2)
        self.assertEqual(self.client.get("/api/v1/public/leaders/").json(), [])

    def test_publish_is_repeatable_and_leaves_out_private_columns(self):
        self.run_import("--publish", *self.details())
        self.run_import("--publish")
        self.assertEqual(LeaderProfile.objects.count(), 2)
        self.assertEqual(LeaderAssignment.objects.count(), 2)
        body = self.client.get("/api/v1/public/leaders/").content.decode()
        self.assertIn("A test biography.", body)
        self.assertIn("/file", body)
        self.assertNotIn(ID_NUMBER, body)
        self.assertNotIn(str(PHONE), body)
        self.assertFalse(LeaderProfile.objects.exclude(public_phone="").exists())

    def test_phones_are_published_only_when_asked(self):
        self.run_import("--publish", "--publish-phones")
        numbers = set(LeaderProfile.objects.values_list("public_phone", flat=True))
        self.assertEqual(numbers, {f"0{PHONE}"})  # the zero Excel dropped is put back
        self.run_import("--publish")  # a later run without the option keeps them
        self.assertFalse(LeaderProfile.objects.filter(public_phone="").exists())
        self.assertNotIn(ID_NUMBER, self.client.get("/api/v1/public/leaders/").content.decode())

    def test_dry_run_saves_nothing(self):
        self.run_import("--dry-run", "--publish", *self.details())
        self.assertFalse(LeaderProfile.objects.exists())
        self.assertFalse((self.folder / "media").exists())
