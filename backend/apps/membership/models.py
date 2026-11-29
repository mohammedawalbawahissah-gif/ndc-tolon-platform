"""The membership register. Political party membership is special personal data
under Ghana's Data Protection Act 2012, so only the approved minimum is held."""

import secrets

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core import crypto
from apps.core.models import BaseModel
from apps.organization.models import Branch

ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"  # no look-alike characters


def new_reference() -> str:
    return "TM-" + "".join(secrets.choice(ALPHABET) for _ in range(8))


class Member(BaseModel):
    class Sex(models.TextChoices):
        FEMALE = "female", "Female"
        MALE = "male", "Male"

    class Verification(models.TextChoices):
        PENDING = "pending", "Waiting for verification"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"

    class Activity(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"

    reference = models.CharField(max_length=12, unique=True, default=new_reference, editable=False)
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="+")
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    other_names = models.CharField(max_length=100, blank=True)
    sex = models.CharField(max_length=6, choices=Sex.choices)
    # Encrypted at rest. The *_index columns are keyed hashes used for exact matching.
    birth_year_enc = models.TextField()
    phone_enc = models.TextField(blank=True)
    phone_index = models.CharField(max_length=64, blank=True, db_index=True)
    party_card_enc = models.TextField(blank=True)
    party_card_index = models.CharField(max_length=64, blank=True)
    date_joined = models.DateField(null=True, blank=True)
    verification = models.CharField(max_length=10, choices=Verification.choices, default=Verification.PENDING)
    activity = models.CharField(max_length=10, choices=Activity.choices, default=Activity.ACTIVE)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    removed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["last_name", "first_name"]
        permissions = [
            ("verify_member", "Can verify membership records"),
            ("export_member", "Can export membership records"),
            ("view_membership_totals", "Can see membership totals only"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["party_card_index"], condition=~Q(party_card_index=""), name="member_card_unique"
            )
        ]

    def __str__(self):
        return self.reference

    @property
    def full_name(self) -> str:
        return " ".join(p for p in (self.first_name, self.other_names, self.last_name) if p)

    @property
    def birth_year(self) -> int | None:
        value = crypto.decrypt(self.birth_year_enc)
        return int(value) if value else None

    @property
    def phone(self) -> str:
        return crypto.decrypt(self.phone_enc)

    @property
    def party_card_number(self) -> str:
        return crypto.decrypt(self.party_card_enc)

    def set_birth_year(self, year: int) -> None:
        self.birth_year_enc = crypto.encrypt(str(year))

    def set_phone(self, phone: str) -> None:
        self.phone_enc = crypto.encrypt(phone)
        self.phone_index = crypto.blind_index(phone)

    def set_party_card(self, number: str) -> None:
        number = "".join(number.split()).upper()
        self.party_card_enc = crypto.encrypt(number)
        self.party_card_index = crypto.blind_index(number)


class ConsentRecord(models.Model):
    class Method(models.TextChoices):
        PAPER = "paper", "Signed paper form"
        IN_PERSON = "in_person", "Agreed in person"

    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="consents")
    notice_version = models.CharField(max_length=30)
    method = models.CharField(max_length=10, choices=Method.choices)
    given_on = models.DateField()
    withdrawn_on = models.DateField(null=True, blank=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["-given_on", "-id"]


class MemberHistory(models.Model):
    """What changed and who changed it. Field names only, never the values."""

    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="history")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")
    action = models.CharField(max_length=40)
    fields = models.JSONField(default=list)
    comment = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]


CONSENT_METHODS = ConsentRecord.Method.choices  # named for the API schema
