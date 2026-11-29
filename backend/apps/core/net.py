"""Client address and rate limiting for anonymous endpoints."""

import hashlib
from datetime import timedelta

from django.conf import settings
from django.db import connection, transaction
from django.utils import timezone
from rest_framework.exceptions import Throttled

from .models import RateHit


def client_ip(request) -> str:
    """The visitor's address.

    X-Forwarded-For can be forged, so it is only read for the number of proxies
    the deployment says it runs behind (TRUSTED_PROXY_COUNT).
    """
    hops = settings.TRUSTED_PROXY_COUNT
    if hops:
        chain = [p.strip() for p in request.META.get("HTTP_X_FORWARDED_FOR", "").split(",") if p.strip()]
        if len(chain) >= hops:
            return chain[-hops]
    return request.META.get("REMOTE_ADDR", "")


def limit(request, bucket: str, *, per_client: int, shared: int, window=timedelta(hours=1)) -> None:
    """Raise 429 when too many submissions arrive.

    Without a trusted proxy every visitor looks like the same address, so only
    the larger shared limit applies.
    """
    ip = client_ip(request) if settings.TRUSTED_PROXY_COUNT else "shared"
    allowed = per_client if settings.TRUSTED_PROXY_COUNT else shared
    key = f"{bucket}:{hashlib.sha256(ip.encode()).hexdigest()[:32]}"
    since = timezone.now() - window
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", [key])
        RateHit.objects.filter(created_at__lt=timezone.now() - timedelta(days=1)).delete()
        if RateHit.objects.filter(key=key, created_at__gte=since).count() >= allowed:
            raise Throttled(detail="Too many submissions. Please try again later.")
        RateHit.objects.create(key=key)
