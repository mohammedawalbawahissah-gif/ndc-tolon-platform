"""Email and phone normalization. Officers sign in with either."""

import re

from django.core.exceptions import ValidationError
from django.core.validators import validate_email

PHONE_MESSAGE = "Enter a Ghana number such as 024 123 4567, or an international number starting with +."


def normalize_email(value: str | None) -> str | None:
    value = (value or "").strip().lower()
    if not value:
        return None
    validate_email(value)
    return value


def normalize_phone(value: str | None) -> str | None:
    """Return +<country><number>. A leading 0 is treated as a Ghana number."""
    raw = re.sub(r"[\s\-().]", "", value or "")
    if not raw:
        return None
    if re.fullmatch(r"0[0-9]{9}", raw):
        raw = "+233" + raw[1:]
    elif re.fullmatch(r"233[0-9]{9}", raw):
        raw = "+" + raw
    if raw.startswith("+233"):
        if not re.fullmatch(r"\+233[0-9]{9}", raw):
            raise ValidationError(PHONE_MESSAGE)
    elif not re.fullmatch(r"\+[1-9][0-9]{7,14}", raw):
        raise ValidationError(PHONE_MESSAGE)
    return raw


def normalize_identifier(value: str) -> tuple[str, str] | None:
    """('email', ...) or ('phone', ...), or None if it is neither."""
    try:
        if "@" in value:
            result = ("email", normalize_email(value))
        else:
            result = ("phone", normalize_phone(value))
    except ValidationError:
        return None
    return result if result[1] else None
