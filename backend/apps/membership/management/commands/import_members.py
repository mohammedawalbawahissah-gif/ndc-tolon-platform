"""Check, then load, a CSV of members. Nothing is saved without --apply.

Problems are reported by row number and field. Personal values are never printed.
"""

import csv

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.identifiers import normalize_identifier
from apps.accounts.models import User
from apps.audit.services import record
from apps.membership.api import MemberSerializer
from apps.organization.models import Branch

COLUMNS = [
    "first_name", "last_name", "other_names", "sex", "birth_year", "phone", "party_card_number",
    "branch_slug", "date_joined", "consent_method", "consent_date", "notice_version",
]  # fmt: skip


class _Rollback(Exception):
    pass


class Command(BaseCommand):
    help = "Import members from a CSV file (dry run unless --apply is given)."

    def add_arguments(self, parser):
        parser.add_argument("path")
        parser.add_argument("--officer", required=True, help="Email or phone of the responsible officer")
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, path, officer, apply, **options):
        if settings.MEMBERSHIP_MODE == "off":
            raise CommandError("The membership register is switched off.")
        match = normalize_identifier(officer)
        actor = User.objects.filter(**{match[0]: match[1]}, is_active=True).first() if match else None
        if actor is None:
            raise CommandError("No officer has that email or phone.")
        with open(path, newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            missing = set(COLUMNS) - set(reader.fieldnames or [])
            if missing:
                raise CommandError(f"Missing columns: {', '.join(sorted(missing))}")
            rows = list(reader)

        good, problems = 0, []
        try:
            with transaction.atomic():
                for number, row in enumerate(rows, start=2):
                    errors = self.load(row, actor)
                    if errors:
                        problems.append((number, errors))
                    else:
                        good += 1
                if problems or not apply:
                    raise _Rollback
                record("member.imported", actor=actor, count=good)
        except _Rollback:
            pass

        for number, errors in problems:
            self.stdout.write(f"Row {number}: {errors}")
        self.stdout.write(f"{good} rows are valid, {len(problems)} have problems.")
        if problems:
            self.stdout.write("Nothing was saved. Correct the file and try again.")
        elif not apply:
            self.stdout.write("Dry run: nothing was saved. Add --apply to import.")
        else:
            self.stdout.write("Imported. Delete the CSV file now.")

    def load(self, row, actor) -> str:
        data = {key: (row.get(key) or "").strip() for key in COLUMNS}
        branch = Branch.objects.filter(slug=data.pop("branch_slug")).first()
        if branch is None:
            return "branch_slug: no such Branch"
        data["branch"] = str(branch.pk)
        if not data["date_joined"]:
            del data["date_joined"]
        serializer = MemberSerializer(data=data)
        if not serializer.is_valid():
            return "; ".join(f"{k}: {' '.join(map(str, v))}" for k, v in serializer.errors.items())
        serializer.save(created_by=actor)
        return ""
