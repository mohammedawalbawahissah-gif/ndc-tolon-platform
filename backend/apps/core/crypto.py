"""Field encryption for the most sensitive values."""

import base64
import hashlib
import hmac

from cryptography.fernet import Fernet, InvalidToken, MultiFernet
from django.conf import settings


def _keys() -> list[str]:
    return settings.FIELD_ENCRYPTION_KEYS


def _fernet() -> MultiFernet:
    # The first key encrypts; older keys remain readable after a key change.
    return MultiFernet([Fernet(key) for key in _keys()])


def derive_key(secret: str) -> str:
    """Development and test only: a key derived from the Django secret."""
    return base64.urlsafe_b64encode(hashlib.sha256(f"field:{secret}".encode()).digest()).decode()


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode() if value else ""


def decrypt(token: str) -> str:
    if not token:
        return ""
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken as exc:
        raise ValueError("A stored value cannot be decrypted. Check FIELD_ENCRYPTION_KEY.") from exc


def blind_index(value: str) -> str:
    """Keyed hash, so an encrypted value can be matched exactly without decrypting the table."""
    if not value:
        return ""
    return hmac.new(settings.BLIND_INDEX_KEY.encode(), value.encode(), hashlib.sha256).hexdigest()
