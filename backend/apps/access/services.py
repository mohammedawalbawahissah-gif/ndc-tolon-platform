"""Authorization. One grant must supply BOTH the permission and the scope."""

from django.apps import apps
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.audit.services import record
from apps.organization.models import Level

from .models import Role, RoleGrant

APPROVE = "access.approve_sensitive_grant"
User = get_user_model()


def _in_force() -> Q:
    now = timezone.now()
    return Q(status=RoleGrant.Status.ACTIVE, starts_at__lte=now) & (
        Q(ends_at__isnull=True) | Q(ends_at__gt=now)
    )


def grants_with(user, perm: str):
    """The officer's current grants whose role includes `perm`."""
    if not (user and user.is_authenticated and user.is_active):
        return RoleGrant.objects.none()
    app_label, codename = perm.split(".")
    return RoleGrant.objects.filter(
        _in_force(),
        user=user,
        role__permissions__codename=codename,
        role__permissions__content_type__app_label=app_label,
    )


def has_permission_anywhere(user, perm: str) -> bool:
    return bool(user.is_active and user.is_superuser) or grants_with(user, perm).exists()


def has_constituency_permission(user, perm: str) -> bool:
    if user.is_active and user.is_superuser:
        return True
    return grants_with(user, perm).filter(level=Level.CONSTITUENCY).exists()


def constituency_permissions(user) -> list[str]:
    """What the officer may do constituency-wide. For showing menus only: every
    endpoint still checks for itself."""
    if not (user.is_active and not user.must_change_password):
        return []
    if user.is_superuser:
        perms = Permission.objects.filter(content_type__app_label__in=our_app_labels())
    else:
        perms = Permission.objects.filter(
            pk__in=RoleGrant.objects.filter(_in_force(), user=user, level=Level.CONSTITUENCY).values(
                "role__permissions"
            )
        )
    return sorted(f"{app}.{code}" for app, code in perms.values_list("content_type__app_label", "codename"))


def may_decide(actor, grant: RoleGrant) -> bool:
    if grant.status != RoleGrant.Status.PENDING or not has_constituency_permission(actor, APPROVE):
        return False
    return actor.is_superuser or actor.pk not in (grant.user_id, grant.created_by_id)


def may_revoke(actor, grant: RoleGrant) -> bool:
    if grant.status not in (RoleGrant.Status.ACTIVE, RoleGrant.Status.PENDING):
        return False
    if not has_constituency_permission(actor, "access.revoke_rolegrant"):
        return False
    # Removing sensitive access is as consequential as giving it.
    return not grant.role.is_sensitive or has_constituency_permission(actor, APPROVE)


def scope_q(user, perm: str, *, area=None, branch=None) -> Q:
    """Filter for the records the officer may reach with `perm`.

    `area` and `branch` name the lookups on the model being filtered that hold
    its Electoral Area id and Branch id. Either may be a tuple of lookups (for
    example a record's own area and its branch's area). Scope flows downward only.
    """
    if has_constituency_permission(user, perm):
        return Q()
    grants = grants_with(user, perm)
    allowed = Q(pk__in=[])  # nothing
    for lookups, level, column in (
        (area, Level.ELECTORAL_AREA, "electoral_area_id"),
        (branch, Level.BRANCH, "branch_id"),
    ):
        if not lookups:
            continue
        ids = grants.filter(level=level).values(column)
        for lookup in (lookups,) if isinstance(lookups, str) else lookups:
            allowed |= Q(**{f"{lookup}__in": ids})
    return allowed


def may_act_on_unit(user, perm: str, *, area=None, branch=None) -> bool:
    """Whether `perm` covers this unit. No unit means constituency-wide."""
    if has_constituency_permission(user, perm):
        return True
    grants = grants_with(user, perm)
    if branch is not None:
        return grants.filter(
            Q(level=Level.BRANCH, branch=branch)
            | Q(level=Level.ELECTORAL_AREA, electoral_area=branch.electoral_area_id)
        ).exists()
    if area is not None:
        return grants.filter(level=Level.ELECTORAL_AREA, electoral_area=area).exists()
    return False


def our_app_labels() -> list[str]:
    return [config.label for config in apps.get_app_configs() if config.name.startswith("apps.")]


def all_permissions(user) -> list[str]:
    """Everything the officer holds in any scope. For menus only."""
    if not (user.is_active and not user.must_change_password):
        return []
    if user.is_superuser:
        perms = Permission.objects.filter(content_type__app_label__in=our_app_labels())
    else:
        perms = Permission.objects.filter(
            pk__in=RoleGrant.objects.filter(_in_force(), user=user).values("role__permissions")
        )
    return sorted(f"{app}.{code}" for app, code in perms.values_list("content_type__app_label", "codename"))


def officers_with(perm: str, *, area=None, branch=None):
    """Active officers whose grant gives `perm` over this unit. Used for notifications."""
    app_label, codename = perm.split(".")
    scope = Q(level=Level.CONSTITUENCY)
    if branch is not None:
        scope |= Q(level=Level.BRANCH, branch=branch)
        area = branch.electoral_area
    if area is not None:
        scope |= Q(level=Level.ELECTORAL_AREA, electoral_area=area)
    grants = RoleGrant.objects.filter(
        _in_force(),
        scope,
        role__permissions__codename=codename,
        role__permissions__content_type__app_label=app_label,
    )
    return User.objects.filter(is_active=True, pk__in=grants.values("user_id"))


def holds_sensitive_access(user) -> bool:
    """Super administrators and holders of a sensitive role that is in force."""
    return (
        user.is_superuser
        or RoleGrant.objects.filter(_in_force(), user=user, role__is_sensitive=True).exists()
    )


def is_protected_account(user) -> bool:
    """Accounts whose credentials only a superuser may change.

    Without this, whoever resets passwords could take over an account that holds
    sensitive access and so bypass the approval rule.
    """
    return (
        user.is_superuser
        or user.role_grants.filter(
            Q(ends_at__isnull=True) | Q(ends_at__gt=timezone.now()),
            status__in=[RoleGrant.Status.ACTIVE, RoleGrant.Status.PENDING],
            role__is_sensitive=True,
        ).exists()
    )


@transaction.atomic
def request_grant(*, actor, user, role: Role, electoral_area=None, branch=None, ends_at=None, request=None):
    if not has_constituency_permission(actor, "access.add_rolegrant"):
        raise PermissionDenied()
    if user == actor and not actor.is_superuser:
        raise PermissionDenied("You cannot give a role to yourself.")
    if not user.is_active:
        raise ValidationError({"user": ["This account is deactivated."]})
    expected = {
        Level.CONSTITUENCY: (False, False),
        Level.ELECTORAL_AREA: (True, False),
        Level.BRANCH: (False, True),
    }[role.level]
    if (electoral_area is not None, branch is not None) != expected:
        raise ValidationError({"role": [f"This role is given at {role.get_level_display()} level."]})
    if ends_at and ends_at <= timezone.now():
        raise ValidationError({"ends_at": ["Choose a time in the future."]})
    duplicate = RoleGrant.objects.filter(
        Q(ends_at__isnull=True) | Q(ends_at__gt=timezone.now()),
        user=user,
        role=role,
        electoral_area=electoral_area,
        branch=branch,
        status__in=[RoleGrant.Status.ACTIVE, RoleGrant.Status.PENDING],
    )
    if duplicate.exists():
        raise ValidationError({"role": ["This officer already has, or is waiting for, this role."]})

    grant = RoleGrant.objects.create(
        user=user,
        role=role,
        level=role.level,
        electoral_area=electoral_area,
        branch=branch,
        ends_at=ends_at,
        status=RoleGrant.Status.PENDING if role.is_sensitive else RoleGrant.Status.ACTIVE,
        created_by=actor,
    )
    record("rolegrant.requested", actor=actor, target=grant, request=request, role=role.code)
    return grant


@transaction.atomic
def decide_grant(*, actor, grant: RoleGrant, approve: bool, request=None):
    grant = RoleGrant.objects.select_for_update().get(pk=grant.pk)
    if not has_constituency_permission(actor, APPROVE):
        raise PermissionDenied()
    if grant.status != RoleGrant.Status.PENDING:
        raise ValidationError({"status": ["Only a waiting request can be decided."]})
    if not actor.is_superuser and actor.pk in (grant.user_id, grant.created_by_id):
        raise PermissionDenied("Someone else must decide this request.")
    grant.status = RoleGrant.Status.ACTIVE if approve else RoleGrant.Status.REJECTED
    grant.decided_by = actor
    grant.decided_at = timezone.now()
    grant.save(update_fields=["status", "decided_by", "decided_at", "updated_at"])
    action = "rolegrant.approved" if approve else "rolegrant.rejected"
    record(action, actor=actor, target=grant, request=request, role=grant.role.code)
    return grant


@transaction.atomic
def revoke_grant(*, actor, grant: RoleGrant, request=None):
    grant = RoleGrant.objects.select_for_update().get(pk=grant.pk)
    if not has_constituency_permission(actor, "access.revoke_rolegrant"):
        raise PermissionDenied()
    # Removing sensitive access is as consequential as giving it.
    if grant.role.is_sensitive and not has_constituency_permission(actor, APPROVE):
        raise PermissionDenied("Only an approver can remove this role.")
    if grant.status not in (RoleGrant.Status.ACTIVE, RoleGrant.Status.PENDING):
        raise ValidationError({"status": ["This grant is not in force."]})
    grant.status = RoleGrant.Status.REVOKED
    grant.decided_by = actor
    grant.decided_at = timezone.now()
    grant.save(update_fields=["status", "decided_by", "decided_at", "updated_at"])
    record("rolegrant.revoked", actor=actor, target=grant, request=request, role=grant.role.code)
    return grant
