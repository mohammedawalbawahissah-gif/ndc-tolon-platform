from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from apps.accounts.identifiers import normalize_identifier
from apps.accounts.models import User
from apps.audit.services import record


class Command(BaseCommand):
    help = "Create a super administrator who signs in with an email address or phone number."

    def handle(self, *args, **options):
        parsed = normalize_identifier(input("Email address or phone number: "))
        if parsed is None:
            raise CommandError("That is not a valid email address or phone number.")
        first_name = input("First name: ").strip()
        last_name = input("Last name: ").strip()
        password = getpass("Password, at least 12 characters (typing stays hidden): ")
        if password != getpass("Type it again: "):
            raise CommandError("The passwords do not match.")
        fields = {parsed[0]: parsed[1], "first_name": first_name, "last_name": last_name}
        try:
            validate_password(password, User(**fields))
            with transaction.atomic():
                user = User.objects.create_superuser(password=password, **fields)
                record("user.superuser_created", target=user, source="command line")
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        except IntegrityError as error:
            raise CommandError("An account with those details already exists.") from error
        self.stdout.write(self.style.SUCCESS("Super administrator created."))
