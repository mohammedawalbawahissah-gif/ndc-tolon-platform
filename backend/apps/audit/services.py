from .models import AuditEvent


def record(action: str, *, actor=None, target=None, request=None, **metadata) -> AuditEvent:
    """Write one audit event. Pass field names or codes in metadata, never values of personal data."""
    if actor is not None and not actor.is_authenticated:
        actor = None
    return AuditEvent.objects.create(
        action=action,
        actor=actor,
        target_type=target._meta.label_lower if target is not None else "",
        target_id=str(target.pk) if target is not None else "",
        # Behind the Next.js proxy this is the proxy's address until deployment
        # configures a trusted forwarded-for header.
        ip_address=request.META.get("REMOTE_ADDR") if request is not None else None,
        metadata=metadata,
    )
