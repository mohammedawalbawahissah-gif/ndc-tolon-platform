"""Records that belong to the constituency, an Electoral Area or a Branch."""

from django.db import models
from django.db.models import Q
from rest_framework import serializers

from apps.access.services import has_constituency_permission, scope_q
from apps.organization.models import Branch, ElectoralArea

# Lookups for scope filtering: an area officer also reaches that area's branches.
AREA = ("electoral_area_id", "branch__electoral_area_id")
BRANCH = "branch_id"


class UnitScoped(models.Model):
    """Neither unit set means constituency-wide."""

    electoral_area = models.ForeignKey(
        ElectoralArea, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT, related_name="+")

    class Meta:
        abstract = True

    @property
    def unit_name(self) -> str:
        return getattr(self.branch or self.electoral_area, "name", "Constituency")


ONE_UNIT_AT_MOST = Q(electoral_area__isnull=True) | Q(branch__isnull=True)


def one_unit_rule(attrs, instance):
    area = attrs.get("electoral_area", getattr(instance, "electoral_area", None))
    branch = attrs.get("branch", getattr(instance, "branch", None))
    if area and branch:
        raise serializers.ValidationError({"branch": "Choose an Electoral Area or a Branch, not both."})


def within(user, perm: str, queryset, *, also: Q | None = None):
    """Records in the officer's scope for `perm`, plus any matching `also`.

    Written with an early return because OR-ing with an empty Q would silently
    drop the "everything" case.
    """
    if has_constituency_permission(user, perm):
        return queryset
    scope = scope_q(user, perm, area=AREA, branch=BRANCH)
    return queryset.filter(scope | also) if also is not None else queryset.filter(scope)
