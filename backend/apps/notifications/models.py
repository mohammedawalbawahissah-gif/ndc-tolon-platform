from django.conf import settings
from django.db import models
from django.db.models import Q


class Notification(models.Model):
    """In-app only. Titles must not carry sensitive personal data."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=250)
    link = models.CharField(max_length=200, blank=True)
    # Stops reminders repeating: one per officer per key.
    key = models.CharField(max_length=120, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["user", "key"], condition=~Q(key=""), name="reminder_once")
        ]
