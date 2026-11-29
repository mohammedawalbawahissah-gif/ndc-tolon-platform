"""Time-based one-time codes from an authenticator app (RFC 6238)."""

import hmac
import io
import secrets
import time

import pyotp
import segno
from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.utils import timezone

from apps.access.services import holds_sensitive_access
from apps.core import crypto

from .models import TwoFactor

ISSUER = "NDC Tolon portal"
PERIOD = 30


def enabled(user) -> bool:
    return TwoFactor.objects.filter(user=user, confirmed_at__isnull=False).exists()


def required(user) -> bool:
    return settings.REQUIRE_TWO_FACTOR and holds_sensitive_access(user)


def must_enrol(user) -> bool:
    return required(user) and not enabled(user)


def start(user) -> dict:
    secret = pyotp.random_base32()
    TwoFactor.objects.update_or_create(
        user=user,
        defaults={
            "secret_enc": crypto.encrypt(secret),
            "confirmed_at": None,
            "last_step": 0,
            "recovery_codes": [],
        },
    )
    label = user.email or user.phone or str(user.pk)
    uri = pyotp.TOTP(secret).provisioning_uri(name=label, issuer_name=ISSUER)
    buffer = io.BytesIO()
    segno.make(uri).save(buffer, kind="svg", scale=5, xmldecl=False, svgns=True)
    return {"secret": secret, "qr_svg": buffer.getvalue().decode()}


def _step_for(device: TwoFactor, code: str) -> int | None:
    totp = pyotp.TOTP(crypto.decrypt(device.secret_enc))
    now = int(time.time()) // PERIOD
    for step in (now, now - 1, now + 1):  # allow a slightly wrong phone clock
        if step > device.last_step and hmac.compare_digest(totp.at(step * PERIOD), code):
            return step
    return None


@transaction.atomic
def confirm(user, code: str) -> list[str] | None:
    device = TwoFactor.objects.select_for_update().filter(user=user, confirmed_at__isnull=True).first()
    if device is None:
        return None
    step = _step_for(device, code.replace(" ", ""))
    if step is None:
        return None
    codes = [f"{secrets.token_hex(3)}-{secrets.token_hex(3)}" for _ in range(8)]
    device.recovery_codes = [make_password(c) for c in codes]
    device.confirmed_at = timezone.now()
    device.last_step = step
    device.save()
    return codes


@transaction.atomic
def verify(user, code: str) -> bool:
    """Accepts an authenticator code or an unused recovery code."""
    device = TwoFactor.objects.select_for_update().filter(user=user, confirmed_at__isnull=False).first()
    if device is None:
        return False
    code = code.replace(" ", "").lower()
    step = _step_for(device, code)
    if step is not None:
        device.last_step = step
        device.save(update_fields=["last_step"])
        return True
    if "-" in code:
        for index, hashed in enumerate(device.recovery_codes):
            if check_password(code, hashed):
                del device.recovery_codes[index]
                device.save(update_fields=["recovery_codes"])
                return True
    return False


def remove(user) -> None:
    TwoFactor.objects.filter(user=user).delete()
