from apps.access.services import officers_with

from .models import Notification


def notify(users, title: str, link: str = "", *, key: str = "", exclude=None) -> int:
    created = 0
    for user in {u.pk: u for u in users if u is not None}.values():
        if not user.is_active or (exclude is not None and user.pk == exclude.pk):
            continue
        if key and Notification.objects.filter(user=user, key=key).exists():
            continue
        Notification.objects.create(user=user, title=title[:250], link=link, key=key)
        created += 1
    return created


def notify_permission(perm: str, title: str, link: str = "", *, area=None, branch=None, **extra) -> int:
    """Tell every officer who can act on this."""
    return notify(officers_with(perm, area=area, branch=branch), title, link, **extra)
