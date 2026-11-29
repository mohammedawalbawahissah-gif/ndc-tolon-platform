from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel, Language


class Enquiry(BaseModel):
    class Kind(models.TextChoices):
        ENQUIRY = "enquiry", "Enquiry"
        FEEDBACK = "feedback", "Feedback"

    class Category(models.TextChoices):
        GENERAL = "general", "General"
        MEMBERSHIP = "membership", "Membership"
        EVENTS = "events", "Events"
        MEDIA = "media", "Media and press"
        PRIVACY = "privacy", "My personal data"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        NEW = "new", "New"
        IN_PROGRESS = "in_progress", "In progress"
        RESOLVED = "resolved", "Resolved"
        SPAM = "spam", "Spam"

    kind = models.CharField(max_length=10, choices=Kind.choices)
    category = models.CharField(max_length=12, choices=Category.choices)
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    message = models.TextField(max_length=3000)
    language = models.CharField(max_length=3, choices=Language.choices, default=Language.ENGLISH)
    consent_given = models.BooleanField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.NEW)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    internal_notes = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "enquiries"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=~Q(phone="") | ~Q(email=""), name="enquiry_has_a_way_to_reply")
        ]
