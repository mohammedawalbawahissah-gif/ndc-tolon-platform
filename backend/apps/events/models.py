from django.db import models
from django.db.models import F, Q

from apps.core.models import BaseModel, Translation
from apps.organization.models import ElectoralArea


class Event(BaseModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Not published"
        PUBLISHED = "published", "Published"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    title = models.CharField(max_length=200)  # working title, used in the portal
    slug = models.SlugField(max_length=90, unique=True)
    starts_at = models.DateTimeField(db_index=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    venue = models.CharField(max_length=200)
    electoral_area = models.ForeignKey(
        ElectoralArea, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    organizer = models.CharField(max_length=150, blank=True)
    contact_phone = models.CharField(max_length=30, blank=True)
    cover = models.ForeignKey(
        "media_library.MediaAsset", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    registration_enabled = models.BooleanField(default=False)
    capacity = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    report_headcount = models.PositiveIntegerField("number who attended", null=True, blank=True)
    report_summary = models.TextField("event report", blank=True)

    class Meta:
        ordering = ["-starts_at"]
        permissions = [("publish_event", "Can approve and publish events")]
        constraints = [
            models.CheckConstraint(
                condition=Q(ends_at__isnull=True) | Q(ends_at__gte=F("starts_at")), name="event_ends_after"
            )
        ]

    def __str__(self):
        return self.title


class EventTranslation(Translation):
    parent = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="translation_set")
    title = models.CharField(max_length=200)
    summary = models.CharField(max_length=500, blank=True)
    description = models.TextField()

    class Meta(Translation.Meta):
        pass


class EventRegistration(BaseModel):
    """Personal data given for one event only. Not a membership record."""

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="registrations")
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    consent_given = models.BooleanField()

    class Meta:
        ordering = ["created_at"]
        constraints = [models.UniqueConstraint(fields=["event", "phone"], name="one_registration_per_phone")]
