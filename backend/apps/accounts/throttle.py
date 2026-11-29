"""Lock an identifier after repeated failures. Stored in PostgreSQL, so no Redis.

There is no per-IP limit yet: behind the proxy every request shares one address.
Add it at deployment, together with a trusted forwarded-for header.
"""

from datetime import timedelta

from django.db import connection
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .identifiers import normalize_identifier
from .models import LoginFailure

MAX_FAILURES = 5
WINDOW = timedelta(minutes=15)


def key_for(identifier: str) -> str:
    parsed = normalize_identifier(identifier)
    value = parsed[1] if parsed else identifier.strip().lower()
    return salted_hmac("login-failure", value, algorithm="sha256").hexdigest()


def lock(key: str) -> None:
    """Serialize attempts for one identifier until the transaction ends."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", [key])


def is_locked(key: str) -> bool:
    since = timezone.now() - WINDOW
    return LoginFailure.objects.filter(key=key, created_at__gt=since).count() >= MAX_FAILURES


def add_failure(key: str) -> None:
    LoginFailure.objects.filter(created_at__lte=timezone.now() - WINDOW).delete()
    LoginFailure.objects.create(key=key)


def clear(key: str) -> None:
    LoginFailure.objects.filter(key=key).delete()
