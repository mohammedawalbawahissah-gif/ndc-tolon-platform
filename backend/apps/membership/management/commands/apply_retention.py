"""Remove personal data that is older than the approved retention periods.

Each period is set by the deployment. Where none is set, nothing is removed,
because the client has to decide how long data is kept.
"""

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.audit.services import record
from apps.contact.models import Enquiry
from apps.events.models import EventRegistration
from apps.membership.models import Member
from apps.membership.services import remove_personal_data


class Command(BaseCommand):
    help = "Apply data retention periods (dry run unless --apply is given)."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    def cutoff(self, months):
        return timezone.now() - timedelta(days=round(months * 30.44))

    def handle(self, *args, apply, **options):
        members = settings.RETENTION_MEMBERS_MONTHS
        enquiries = settings.RETENTION_ENQUIRIES_MONTHS
        registrations = settings.RETENTION_REGISTRATIONS_MONTHS
        counts = {}
        if members:
            old = Member.objects.filter(removed_at__isnull=True, updated_at__lt=self.cutoff(members)).exclude(
                activity=Member.Activity.ACTIVE, verification__in=["verified", "pending"]
            )
            counts["inactive or rejected members"] = old.count()
            if apply:
                for member in old:
                    remove_personal_data(member, reason="Retention period ended")
        if enquiries:
            old = Enquiry.objects.filter(
                status__in=["resolved", "spam"], updated_at__lt=self.cutoff(enquiries)
            )
            counts["closed website messages"] = old.count()
            if apply:
                old.delete()
        if registrations:
            old = EventRegistration.objects.filter(event__starts_at__lt=self.cutoff(registrations))
            counts["event registrations"] = old.count()
            if apply:
                old.delete()
        if not counts:
            self.stdout.write("No retention period has been approved and set. Nothing to do.")
            return
        for name, count in counts.items():
            self.stdout.write(f"{count} {name} {'removed' if apply else 'would be removed'}.")
        if apply:
            record("retention.applied", counts=counts)
