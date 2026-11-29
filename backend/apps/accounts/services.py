import secrets
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.access.services import has_constituency_permission, is_protected_account
from apps.audit.services import record

from . import throttle
from .models import User

TEMPORARY_PASSWORD_LIFETIME = timedelta(hours=48)
# No 0/O, 1/l/I: officers may have to copy this by hand.
ALPHABET = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789"


def generate_temporary_password() -> str:
    return "-".join("".join(secrets.choice(ALPHABET) for _ in range(5)) for _ in range(3))


def set_temporary_password(user: User) -> str:
    password = generate_temporary_password()
    user.set_password(password)  # also ends the officer's existing sessions
    user.must_change_password = True
    user.temporary_password_expires_at = timezone.now() + TEMPORARY_PASSWORD_LIFETIME
    return password


def ensure_may_manage(actor: User, target: User, perm: str = "accounts.change_user") -> None:
    if not has_constituency_permission(actor, perm):
        raise PermissionDenied()
    if actor.is_superuser:
        return
    if target == actor:
        raise PermissionDenied("Another administrator must change your account.")
    if is_protected_account(target):
        raise PermissionDenied(
            "This account holds sensitive access. Only a super administrator can change it."
        )


def may_manage(actor: User, target: User) -> bool:
    try:
        ensure_may_manage(actor, target)
    except PermissionDenied:
        return False
    return True


def _clear_lockout(user: User) -> None:
    for identifier in (user.email, user.phone):
        if identifier:
            throttle.clear(throttle.key_for(identifier))


@transaction.atomic
def create_officer(*, actor, request=None, **fields) -> tuple[User, str]:
    if not has_constituency_permission(actor, "accounts.add_user"):
        raise PermissionDenied()
    user = User(username=User._meta.get_field("id").get_default().hex, **fields)
    password = set_temporary_password(user)
    user.save()
    record("user.created", actor=actor, target=user, request=request)
    return user, password


@transaction.atomic
def update_officer(*, actor, user: User, request=None, **fields) -> User:
    ensure_may_manage(actor, user)
    for name, value in fields.items():
        setattr(user, name, value)
    if not (user.email or user.phone):
        raise ValidationError({"email": ["Give an email address or a phone number."]})
    user.save()
    record("user.updated", actor=actor, target=user, request=request, fields=sorted(fields))
    return user


@transaction.atomic
def reset_password(*, actor, user: User, request=None) -> str:
    ensure_may_manage(actor, user)
    password = set_temporary_password(user)
    user.save()
    _clear_lockout(user)
    record("user.password_reset", actor=actor, target=user, request=request)
    return password


@transaction.atomic
def set_active(*, actor, user: User, active: bool, request=None) -> User:
    ensure_may_manage(actor, user)
    user.is_active = active
    user.save(update_fields=["is_active"])
    record("user.activated" if active else "user.deactivated", actor=actor, target=user, request=request)
    return user
