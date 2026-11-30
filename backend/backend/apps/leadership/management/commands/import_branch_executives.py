"""Load branch executives from a prepared workbook.

The workbook has three sheets:
  Electoral Areas: CODE, NAME (leave NAME empty until it is confirmed)
  Branches:        CODE, NAME
  Officers:        BRANCH CODE, POSITION, NAME, TELEPHONE

Telephone numbers are read only with --publish-phones. Nothing else about a person is read.
This is a first load: names already saved are never overwritten, so portal corrections stay.
"""

from collections import defaultdict
from pathlib import Path

import openpyxl
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from apps.audit.services import record
from apps.leadership.api import current_assignments
from apps.leadership.models import LeaderAssignment, LeaderProfile
from apps.organization.models import Branch, Constituency, ElectoralArea, Level, Position

from .import_executives import local_phone

SOURCE = "branch executive import"
SHEETS = {
    "Electoral Areas": ["CODE", "NAME"],
    "Branches": ["CODE", "NAME"],
    "Officers": ["BRANCH CODE", "POSITION", "NAME", "TELEPHONE"],
}


def unnamed(code: str) -> str:
    return f"Electoral Area {code} (name to be confirmed)"


def read_sheet(book, title: str, wanted: list[str]) -> list[list[str]]:
    if title not in book.sheetnames:
        raise CommandError(f'The workbook has no sheet called "{title}".')
    rows = book[title].iter_rows(values_only=True)
    headings = [str(cell or "").strip().upper() for cell in next(rows, [])]
    if not set(wanted) <= set(headings):
        raise CommandError(f'Sheet "{title}" needs the columns {", ".join(wanted)}.')
    columns = [headings.index(name) for name in wanted]
    result = []
    for row in rows:
        values = [row[i] if i < len(row) else None for i in columns]
        if any(value not in (None, "") for value in values):
            result.append(values)
    return result


def text(value) -> str:
    return " ".join(str(value or "").split())


def read_workbook(path: Path, with_phones: bool):
    book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        areas = {text(c).upper(): text(n) for c, n in read_sheet(book, "Electoral Areas", ["CODE", "NAME"])}
        branches = {text(c).upper(): text(n) for c, n in read_sheet(book, "Branches", ["CODE", "NAME"])}
        wanted = SHEETS["Officers"] if with_phones else SHEETS["Officers"][:3]
        officers = []
        for code, position, name, *phone in read_sheet(book, "Officers", wanted):
            code, position, name = text(code).upper(), text(position), text(name)
            if not (code and position and name):
                raise CommandError(f"An officer row for branch {code or '?'} is incomplete.")
            if code not in branches:
                raise CommandError(f"Branch code {code} is not on the Branches sheet.")
            officers.append((code, position, name, local_phone(phone[0]) if with_phones else ""))
    finally:
        book.close()  # Windows keeps an open file locked
    if not officers:
        raise CommandError("The Officers sheet is empty.")
    for code, name in branches.items():
        if not name:
            raise CommandError(f"Branch {code} has no name.")
        if code[:5] not in areas:
            raise CommandError(f"Electoral Area {code[:5]} is not on the Electoral Areas sheet.")
    return areas, branches, officers


class Command(BaseCommand):
    help = "Create Electoral Areas, Branches and branch executive profiles from a prepared .xlsx."

    def add_arguments(self, parser):
        parser.add_argument("workbook", type=Path)
        parser.add_argument("--publish", action="store_true", help="Show the profiles on the website.")
        parser.add_argument(
            "--publish-phones",
            action="store_true",
            help="With --publish: put the numbers on the public profiles. Needs each person's agreement.",
        )
        parser.add_argument(
            "--without-area-names",
            action="store_true",
            help="With --publish: show officers by branch only while Electoral Areas are unnamed.",
        )
        parser.add_argument("--dry-run", action="store_true", help="Show what would happen, change nothing.")

    def handle(self, *args, **options):
        if not options["workbook"].is_file():
            raise CommandError(f"File not found: {options['workbook']}")
        if options["publish_phones"] and not options["publish"]:
            raise CommandError("--publish-phones can only be used together with --publish.")
        areas, branches, officers = read_workbook(options["workbook"], options["publish_phones"])
        missing = sorted({code[:5] for code in branches if not areas[code[:5]]})
        if options["publish"] and missing and not options["without_area_names"]:
            raise CommandError(
                f"Not published: {len(missing)} Electoral Areas still have no name "
                f"({', '.join(missing[:5])}...). "
                "Fill in the Electoral Areas sheet, or add --without-area-names."
            )
        with transaction.atomic():
            self.load(areas, branches, officers, options)
            if options["dry_run"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING("Dry run: nothing was saved."))

    def load(self, areas, branches, officers, options):
        units = self.load_units(areas, branches)
        positions = self.load_positions(officers)

        wanted = defaultdict(list)
        for code, title, name, phone in officers:
            wanted[(code, title.lower())].append((name, phone))

        created = kept = 0
        for (code, title), rows in wanted.items():
            branch, position = units[code], positions[title]
            held = list(
                LeaderAssignment.objects.filter(
                    current_assignments(), branch=branch, position=position
                ).select_related("leader")
            )
            # Match by name first; then pair what is left, so a corrected name is not added twice.
            pairs, unmatched = [], []
            for name, phone in rows:
                match = next((a for a in held if a.leader.full_name.lower() == name.lower()), None)
                if match:
                    held.remove(match)
                    pairs.append((match.leader, phone))
                else:
                    unmatched.append((name, phone))
            for name, phone in unmatched:
                if held:
                    leader = held.pop(0).leader
                    self.stdout.write(f"{code} {position.title}: kept the saved name.")
                    pairs.append((leader, phone))
                    continue
                leader = LeaderProfile.objects.create(full_name=name, order=position.order)
                LeaderAssignment.objects.create(leader=leader, position=position, branch=branch)
                record("leaderprofile.created", target=leader, source=SOURCE)
                created += 1
                self.update(leader, phone, options)
            for leader, phone in pairs:
                kept += 1
                self.update(leader, phone, options)

        state = "on the website" if options["publish"] else "saved but NOT published"
        self.stdout.write(
            self.style.SUCCESS(
                f"{len(units)} branches; {created} officers added, {kept} already there; {state}."
            )
        )

    def update(self, leader, phone, options):
        changed = []
        if phone and leader.public_phone != phone:
            leader.public_phone = phone
            changed.append("public_phone")
        publish = options["publish"] and leader.status != LeaderProfile.Status.PUBLISHED
        if publish:
            leader.status = LeaderProfile.Status.PUBLISHED
            changed.append("status")
        if changed:
            leader.save(update_fields=[*changed, "updated_at"])
        if "public_phone" in changed:
            record("leaderprofile.updated", target=leader, source=SOURCE, phone_added=True)
        if publish:
            record("leaderprofile.publish", target=leader, source=SOURCE)
        # A headshot attached while the profile was a draft becomes visible with it.
        if options["publish"] and leader.photo and not leader.photo.is_public:
            leader.photo.is_public = True
            leader.photo.save(update_fields=["is_public", "updated_at"])
            record("mediaasset.publish", target=leader.photo, source=SOURCE)

    def load_units(self, areas, branches):
        constituency = Constituency.objects.first() or Constituency.objects.create(name="Tolon", slug="tolon")
        area_units = {}
        for code in sorted({code[:5] for code in branches}):
            name = areas[code]
            area = ElectoralArea.objects.filter(code__iexact=code).first()
            if area is None and name:
                area = ElectoralArea.objects.filter(constituency=constituency, name__iexact=name).first()
            if area is None:
                # Without a confirmed name the area stays off the public website.
                area = ElectoralArea.objects.create(
                    constituency=constituency,
                    name=name or unnamed(code),
                    code=code,
                    slug=f"ea-{code.lower()}",
                    is_active=bool(name),
                )
                record("electoralarea.created", target=area, source=SOURCE)
            elif name and area.name == unnamed(code):
                area.name, area.is_active = name, True
                area.save(update_fields=["name", "is_active", "updated_at"])
                record("electoralarea.updated", target=area, source=SOURCE)
            area_units[code] = area

        units = {}
        for code, name in branches.items():
            area = area_units[code[:5]]
            branch = Branch.objects.filter(code__iexact=code).first()
            if branch is None:
                if Branch.objects.filter(electoral_area=area, name__iexact=name).exists():
                    name = f"{name} ({code})"
                branch = Branch.objects.create(
                    electoral_area=area,
                    name=name,
                    code=code,
                    slug=f"{slugify(name)[:100]}-{code.lower()}",
                )
                record("branch.created", target=branch, source=SOURCE)
            units[code] = branch
        return units

    def load_positions(self, officers):
        positions = {}
        for _, title, _, _ in officers:
            if title.lower() in positions:
                continue
            position = Position.objects.filter(title__iexact=title, level=Level.BRANCH).first()
            positions[title.lower()] = position or Position.objects.create(
                title=title, level=Level.BRANCH, order=len(positions) + 1
            )
        return positions
