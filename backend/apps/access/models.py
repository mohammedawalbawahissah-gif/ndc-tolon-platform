from django.conf import settings
from django.contrib.auth.models import Permission
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.core.models import BaseModel
from apps.organization.models import Branch, ElectoralArea, Level


class Role(BaseModel):
    """Defined in code (apps/access/roles.py) and written by `sync_roles`.

    There is deliberately no API for editing roles.
    """

    code = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=100)
    level = models.CharField(max_length=20, choices=Level.choices)
    is_sensitive = models.BooleanField(default=False)
    permissions = models.ManyToManyField(Permission, blank=True, related_name="+")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class RoleGrant(BaseModel):
    """A role given to one officer within one scope."""

    class Status(models.TextChoices):
        PENDING = "pending", "Waiting for approval"
        ACTIVE = "active", "Active"
        REJECTED = "rejected", "Rejected"
        REVOKED = "revoked", "Revoked"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="role_grants")
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="grants")
    level = models.CharField(max_length=20, choices=Level.choices)
    electoral_area = models.ForeignKey(ElectoralArea, null=True, blank=True, on_delete=models.PROTECT)
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT)
    status = models.CharField(max_length=10, choices=Status.choices)
    starts_at = models.DateTimeField(default=timezone.now)
    ends_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [
            ("approve_sensitive_grant", "Can approve sensitive role grants"),
            ("revoke_rolegrant", "Can revoke role grants"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(level=Level.CONSTITUENCY, electoral_area__isnull=True, branch__isnull=True)
                | Q(level=Level.ELECTORAL_AREA, electoral_area__isnull=False, branch__isnull=True)
                | Q(level=Level.BRANCH, electoral_area__isnull=True, branch__isnull=False),
                name="rolegrant_scope_matches_level",
            ),
        ]
