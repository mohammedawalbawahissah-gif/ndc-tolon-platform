import io
import shutil
import tempfile
from pathlib import Path

import openpyxl
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from apps.leadership.models import LeaderAssignment, LeaderProfile
from apps.organization.models import Branch, ElectoralArea

PHONE = "0240000000"


class ImportBranchExecutivesTests(TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)

    def workbook(self, area_name="", chair="Test Chair"):
        book = openpyxl.Workbook()
        areas = book.active
        areas.title = "Electoral Areas"
        for row in [["CODE", "NAME"], ["M9901", area_name]]:
            areas.append(row)
        branches = book.create_sheet("Branches")
        for row in [["CODE", "NAME"], ["M990101A", "Test School"], ["M990101B", "Test School"]]:
            branches.append(row)
        officers = book.create_sheet("Officers")
        for row in [
            ["BRANCH CODE", "POSITION", "NAME", "TELEPHONE"],
            ["M990101A", "Chairman", chair, PHONE],
            ["M990101A", "Other Member", "Test Member", PHONE],
            ["M990101A", "Other Member", "Test Member", PHONE],
            ["M990101B", "Chairman", "Test Chair", PHONE],
        ]:
            officers.append(row)
        path = self.folder / "branches.xlsx"
        book.save(path)
        return str(path)

    def run_import(self, path, *args):
        out = io.StringIO()
        call_command("import_branch_executives", path, *args, stdout=out)
        return out.getvalue()

    def test_loads_unpublished_without_phones_and_hides_unnamed_areas(self):
        self.run_import(self.workbook())
        self.assertEqual(LeaderProfile.objects.count(), 4)
        self.assertFalse(LeaderProfile.objects.exclude(status="draft").exists())
        self.assertFalse(LeaderProfile.objects.exclude(public_phone="").exists())
        self.assertFalse(ElectoralArea.objects.get().is_active)
        self.assertEqual(Branch.objects.count(), 2)
        self.assertEqual(self.client.get("/api/v1/public/leaders/?level=branch").json(), [])
        self.assertEqual(self.client.get("/api/v1/public/structure/").json(), [])

    def test_running_again_adds_nobody_and_keeps_corrected_names(self):
        self.run_import(self.workbook())
        chair = LeaderAssignment.objects.get(branch__code="M990101A", position__title="Chairman").leader
        chair.full_name = "Corrected Name"
        chair.save()
        self.run_import(self.workbook(area_name="Test Area"))
        self.assertEqual(LeaderProfile.objects.count(), 4)
        chair.refresh_from_db()
        self.assertEqual(chair.full_name, "Corrected Name")
        area = ElectoralArea.objects.get()
        self.assertEqual((area.name, area.is_active), ("Test Area", True))

    def test_publishing_needs_area_names(self):
        with self.assertRaises(CommandError):
            self.run_import(self.workbook(), "--publish")
        self.assertEqual(LeaderProfile.objects.count(), 0)

    def test_publish_shows_names_but_no_phones_unless_asked(self):
        path = self.workbook(area_name="Test Area")
        self.run_import(path, "--publish")
        rows = self.client.get("/api/v1/public/leaders/?level=branch").json()
        self.assertEqual(len(rows), 4)
        self.assertEqual({row["public_phone"] for row in rows}, {""})
        self.run_import(path, "--publish", "--publish-phones")
        rows = self.client.get("/api/v1/public/leaders/?level=branch").json()
        self.assertEqual({row["public_phone"] for row in rows}, {PHONE})
        self.assertEqual(LeaderProfile.objects.count(), 4)

    def test_can_publish_by_branch_while_areas_are_unnamed(self):
        self.run_import(self.workbook(), "--publish", "--without-area-names")
        rows = self.client.get("/api/v1/public/leaders/?level=branch").json()
        self.assertEqual(len(rows), 4)
        self.assertEqual({row["area"] for row in rows}, {None})
        self.assertTrue(all(row["unit"] for row in rows))
        self.assertEqual(self.client.get("/api/v1/public/structure/").json(), [])

    def test_phones_cannot_be_loaded_without_publishing(self):
        with self.assertRaises(CommandError):
            self.run_import(self.workbook(), "--publish-phones")

    def test_dry_run_saves_nothing(self):
        self.run_import(self.workbook(), "--dry-run")
        self.assertEqual(LeaderProfile.objects.count() + Branch.objects.count(), 0)
