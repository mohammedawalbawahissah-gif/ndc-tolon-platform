"""Attach headshots to branch executives already loaded by import_branch_executives.

Takes a .zip holding manifest.csv (BRANCH CODE, POSITION, NAME, FILE) and the pictures.
A photo is private until its profile is published. Profiles that already have a photo are
left alone. The zip is read in place; nothing is extracted.
"""

import csv
import io
import zipfile
from collections import Counter
from pathlib import Path

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from rest_framework.serializers import ValidationError

from apps.audit.services import record
from apps.core.files import clean_image
from apps.leadership.api import current_assignments
from apps.leadership.models import LeaderAssignment, LeaderProfile
from apps.media_library.models import Album, MediaAsset

SOURCE = "branch photo import"
# A non-public album keeps the portraits out of the public gallery.
ALBUM = "Branch executive portraits (do not show on website)"
COLUMNS = ["BRANCH CODE", "POSITION", "NAME", "FILE"]


def read_manifest(archive: zipfile.ZipFile) -> list[dict]:
    try:
        text = archive.read("manifest.csv").decode("utf-8-sig")
    except KeyError as error:
        raise CommandError("The zip has no manifest.csv.") from error
    reader = csv.DictReader(io.StringIO(text))
    if not set(COLUMNS) <= set(reader.fieldnames or []):
        raise CommandError(f"manifest.csv needs the columns {', '.join(COLUMNS)}.")
    rows = list(reader)
    missing = [row["FILE"] for row in rows if row["FILE"] not in set(archive.namelist())]
    if missing:
        raise CommandError(f"{len(missing)} pictures in manifest.csv are not in the zip.")
    return rows


def find_leaders(rows: list[dict]):
    """(row, profile or None). Match by name; a sole office holder also matches after a rename."""
    listed = Counter((row["BRANCH CODE"], row["POSITION"].lower()) for row in rows)
    used = set()
    for row in rows:
        held = list(
            LeaderAssignment.objects.filter(
                current_assignments(),
                branch__code__iexact=row["BRANCH CODE"],
                position__title__iexact=row["POSITION"],
            ).select_related("leader", "leader__photo")
        )
        leader = next(
            (
                a.leader
                for a in held
                if a.leader.full_name.lower() == row["NAME"].lower() and a.leader.pk not in used
            ),
            None,
        )
        if leader is None and len(held) == 1 and listed[(row["BRANCH CODE"], row["POSITION"].lower())] == 1:
            leader = held[0].leader
        if leader:
            used.add(leader.pk)
        yield row, leader


class Command(BaseCommand):
    help = "Attach headshots from a prepared .zip to branch executive profiles."

    def add_arguments(self, parser):
        parser.add_argument("archive", type=Path)
        parser.add_argument("--dry-run", action="store_true", help="Check the matches, change nothing.")

    def handle(self, *args, **options):
        path = options["archive"]
        if not path.is_file():
            raise CommandError(f"File not found: {path}")
        if not zipfile.is_zipfile(path):
            raise CommandError("That file is not a .zip.")
        added = had = unmatched = 0
        with zipfile.ZipFile(path) as archive, transaction.atomic():
            album = None
            for row, leader in find_leaders(read_manifest(archive)):
                if leader is None:
                    unmatched += 1
                    self.stdout.write(
                        self.style.WARNING(
                            f"No match: {row['BRANCH CODE']} {row['POSITION']} ({row['FILE']})"
                        )
                    )
                    continue
                if leader.photo_id:
                    had += 1
                    continue
                added += 1
                if options["dry_run"]:
                    continue
                album = album or Album.objects.get_or_create(title=ALBUM)[0]
                self.attach(leader, archive.read(row["FILE"]), row["FILE"], album)
        verb = "would be added" if options["dry_run"] else "added"
        self.stdout.write(
            self.style.SUCCESS(f"{added} photos {verb}; {had} already had one; {unmatched} not matched.")
        )

    def attach(self, leader, data: bytes, name: str, album):
        try:
            content, width, height = clean_image(File(io.BytesIO(data), name=name))
        except ValidationError as error:
            raise CommandError(f"{name} could not be used: {error.detail}") from error
        asset = MediaAsset.objects.create(
            title=f"Photo of {leader.full_name}",
            file=content,
            width=width,
            height=height,
            album=album,
            is_public=leader.status == LeaderProfile.Status.PUBLISHED,
        )
        leader.photo = asset
        leader.save(update_fields=["photo", "updated_at"])
        record("mediaasset.created", target=asset, source=SOURCE)
