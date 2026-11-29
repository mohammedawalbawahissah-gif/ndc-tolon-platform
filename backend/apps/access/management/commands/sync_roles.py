from django.contrib.auth.models import Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.access.models import Role
from apps.access.roles import ROLES


class Command(BaseCommand):
    help = "Create or update the standard roles from apps/access/roles.py."

    @transaction.atomic
    def handle(self, *args, **options):
        for code, (name, level, sensitive, perms) in ROLES.items():
            role, _ = Role.objects.update_or_create(
                code=code, defaults={"name": name, "level": level, "is_sensitive": sensitive}
            )
            found = []
            for perm in perms:
                app_label, codename = perm.split(".")
                try:
                    found.append(Permission.objects.get(content_type__app_label=app_label, codename=codename))
                except Permission.DoesNotExist as error:
                    raise CommandError(f"Unknown permission {perm}. Run migrate first.") from error
            role.permissions.set(found)
        self.stdout.write(self.style.SUCCESS(f"{len(ROLES)} roles are up to date."))
