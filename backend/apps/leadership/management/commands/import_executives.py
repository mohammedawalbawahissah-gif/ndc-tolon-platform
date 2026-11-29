"""Load the constituency executive list from the party's spreadsheet.

Only the S/N, NAME and POSITION columns are read, plus CONTACT when --publish-phones
is given. Identity numbers in the file are never read into the database.
"""

from datetime import timedelta
from pathlib import Path

import openpyxl
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from rest_framework.serializers import ValidationError

from apps.audit.services import record
from apps.core.files import clean_image
from apps.core.models import Language, Translation
from apps.leadership.api import current_assignments
from apps.leadership.models import LeaderAssignment, LeaderProfile, LeaderTranslation
from apps.media_library.models import MediaAsset
from apps.organization.models import Level, Position

SOURCE = "executive list import"


def tidy(value) -> str:
    """ "DR. JANE  DOE" -> "Dr. Jane Doe" """
    return " ".join(word.capitalize() for word in str(value or "").split())


def local_phone(value) -> str:
    """A ten-digit Ghana number, or "". Excel drops the leading zero from numbers."""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    digits = "".join(ch for ch in str(value or "") if ch.isdigit())
    if len(digits) == 12 and digits.startswith("233"):
        digits = digits[3:]
    if len(digits) == 9 and not digits.startswith("0"):
        digits = "0" + digits
    return digits if len(digits) == 10 and digits.startswith("0") else ""


def read_list(path: Path, with_phones: bool = False) -> list[tuple]:
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        return rows_from(book.active, with_phones)
    finally:
        book.close()  # Windows keeps an open file locked


def rows_from(sheet, with_phones: bool) -> list[tuple]:
    """(number, name, position, phone). The phone is None unless it was asked for."""
    wanted = ["S/N", "NAME", "POSITION"] + (["CONTACT"] if with_phones else [])
    columns = None
    rows = []
    for row in sheet.iter_rows(values_only=True):
        if columns is None:
            headings = [str(cell or "").strip().upper() for cell in row]
            if set(wanted) <= set(headings):
                columns = [headings.index(name) for name in wanted]
            continue
        number, name, position, *contact = (row[i] if i < len(row) else None for i in columns)
        if name and position:
            phone = local_phone(contact[0]) if with_phones else None
            rows.append((int(number), tidy(name), tidy(position), phone))
    if columns is None:
        raise CommandError(f"No heading row with {', '.join(wanted)} was found.")
    if not rows:
        raise CommandError("The list has no names.")
    return rows


class Command(BaseCommand):
    help = "Create or update constituency executive profiles from an .xlsx list."

    def add_arguments(self, parser):
        parser.add_argument("spreadsheet", type=Path)
        parser.add_argument("--publish", action="store_true", help="Show the profiles on the website now.")
        parser.add_argument(
            "--publish-phones",
            action="store_true",
            help="Put the CONTACT numbers on the public profiles. Needs each person's agreement.",
        )
        parser.add_argument("--end-others", action="store_true", help="End offices that are not in the list.")
        parser.add_argument("--secretary-name", help="How the secretary's name should appear.")
        parser.add_argument("--secretary-photo", type=Path)
        parser.add_argument("--secretary-bio", type=Path, help="A text file with the biography.")
        parser.add_argument("--dry-run", action="store_true", help="Show what would happen, change nothing.")

    def handle(self, *args, **options):
        for key in ("spreadsheet", "secretary_photo", "secretary_bio"):
            if options[key] and not options[key].is_file():
                raise CommandError(f"File not found: {options[key]}")
        with transaction.atomic():
            self.load(options)
            if options["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("Dry run: nothing was saved."))

    def load(self, options):
        rows = read_list(options["spreadsheet"], options["publish_phones"])
        kept = []
        secretary = None
        for number, name, title, phone in rows:
            is_secretary = title.lower() == "secretary"
            shown = (options["secretary_name"] if is_secretary else None) or name
            position = Position.objects.filter(title__iexact=title, level=Level.CONSTITUENCY).first()
            if position is None:
                position = Position.objects.create(title=title, level=Level.CONSTITUENCY, order=number)
            elif position.order != number and not any(k.position_id == position.pk for k in kept):
                position.order = number
                position.save(update_fields=["order", "updated_at"])

            leader = (
                LeaderProfile.objects.filter(full_name__iexact=shown).first()
                or LeaderProfile.objects.filter(full_name__iexact=name).first()
            )
            verb = "updated" if leader else "created"
            leader = leader or LeaderProfile()
            leader.full_name = shown
            leader.order = number
            if phone:
                leader.public_phone = phone
            elif options["publish_phones"]:
                self.stdout.write(self.style.WARNING(f"No usable phone number for {shown}."))
            if options["publish"]:
                leader.status = LeaderProfile.Status.PUBLISHED
            leader.save()
            record(f"leaderprofile.{verb}", target=leader, source=SOURCE, phone_added=bool(phone))
            if options["publish"]:
                record("leaderprofile.publish", target=leader, source=SOURCE)

            assignment = LeaderAssignment.objects.filter(
                current_assignments(), leader=leader, position=position
            ).first() or LeaderAssignment.objects.create(leader=leader, position=position)
            kept.append(assignment)
            if is_secretary:
                secretary = leader
            self.stdout.write(f"{number:>3}. {shown} - {position.title} ({verb})")

        self.handle_others(kept, options["end_others"])
        self.add_details(secretary, options)
        state = "on the website" if options["publish"] else "saved but NOT yet published"
        self.stdout.write(self.style.SUCCESS(f"{len(rows)} executives {state}."))

    def handle_others(self, kept, end):
        others = LeaderAssignment.objects.filter(
            current_assignments(), position__level=Level.CONSTITUENCY
        ).exclude(pk__in=[a.pk for a in kept])
        for assignment in others.select_related("leader", "position"):
            label = f"{assignment.leader.full_name} - {assignment.position.title}"
            if end:
                assignment.ends_on = timezone.localdate() - timedelta(days=1)
                assignment.save(update_fields=["ends_on", "updated_at"])
                record("leaderassignment.updated", target=assignment, source=SOURCE)
                self.stdout.write(f"Ended, not in the list: {label}")
            else:
                self.stdout.write(self.style.WARNING(f"Not in the list, left as it is: {label}"))

    def add_details(self, secretary, options):
        photo, bio = options["secretary_photo"], options["secretary_bio"]
        if not (photo or bio):
            return
        if secretary is None:
            raise CommandError('The list has no position called "Secretary".')
        if photo:
            self.add_photo(secretary, photo, options)
        if bio:
            text = bio.read_text(encoding="utf-8-sig").strip()
            if not text:
                raise CommandError("The biography file is empty.")
            wording, _ = LeaderTranslation.objects.get_or_create(parent=secretary, language=Language.ENGLISH)
            wording.biography = text
            approved = options["publish"]
            # Unpublished wording waits in the portal for someone to approve it.
            wording.status = Translation.Status.APPROVED if approved else Translation.Status.IN_REVIEW
            wording.approved_at = timezone.now() if approved else None
            wording.approved_by = None
            wording.save()
            record("leaderprofile.translation_saved", target=secretary, language="en", source=SOURCE)
            self.stdout.write("Biography added.")

    def add_photo(self, leader, path, options):
        with path.open("rb") as handle:
            try:
                content, width, height = clean_image(File(handle, name=path.name))
            except ValidationError as error:
                raise CommandError(f"The photo could not be used: {error.detail}") from error
        if options["dry_run"]:
            return  # files are not part of the database, so none is written
        asset = MediaAsset.objects.create(
            title=f"Photo of {leader.full_name}",
            file=content,
            width=width,
            height=height,
            is_public=options["publish"],
        )
        leader.photo = asset
        leader.save(update_fields=["photo", "updated_at"])
        record("mediaasset.created", target=asset, source=SOURCE)
        self.stdout.write("Photo added.")
