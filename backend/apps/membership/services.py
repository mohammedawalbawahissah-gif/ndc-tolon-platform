"""Rules shared by the register screens, the import and the retention job."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.identifiers import normalize_phone

from .models import ConsentRecord, Member, MemberHistory


def clean_birth_year(year: int) -> int:
    latest = timezone.localdate().year - settings.MEMBERSHIP_MINIMUM_AGE
    if not 1900 <= year <= latest:
        raise ValidationError(f"Enter a year from 1900 to {latest}.")
    return year


def clean_phone(value: str) -> str:
    return normalize_phone(value) or "" if value else ""


def history(member, actor, action: str, fields=(), comment: str = "") -> None:
    MemberHistory.objects.create(
        member=member, actor=actor, action=action, fields=sorted(fields), comment=comment
    )


def add_consent(member, actor, *, method: str, given_on, notice_version: str) -> None:
    ConsentRecord.objects.create(
        member=member, method=method, given_on=given_on, notice_version=notice_version, recorded_by=actor
    )


@transaction.atomic
def remove_personal_data(member: Member, actor=None, reason: str = "") -> None:
    """Strip identity from a record while keeping that a record existed."""
    member.first_name, member.last_name, member.other_names = "Removed", "record", ""
    member.birth_year_enc = ""
    member.phone_enc = member.phone_index = ""
    member.party_card_enc = member.party_card_index = ""
    member.date_joined = None
    member.activity = Member.Activity.INACTIVE
    member.removed_at = timezone.now()
    member.save()
    history(member, actor, "personal_data_removed", comment=reason)
