from django.db import models

from apps.core.models import BaseModel
from apps.core.units import ONE_UNIT_AT_MOST, UnitScoped


class Meeting(UnitScoped, BaseModel):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        HELD = "held", "Held"
        CANCELLED = "cancelled", "Cancelled"

    title = models.CharField(max_length=200)
    starts_at = models.DateTimeField(db_index=True)
    venue = models.CharField(max_length=200)
    agenda = models.TextField(blank=True)
    minutes = models.TextField(blank=True)
    attendance_count = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.SCHEDULED)

    class Meta:
        ordering = ["-starts_at"]
        constraints = [models.CheckConstraint(condition=ONE_UNIT_AT_MOST, name="meeting_one_unit")]

    def __str__(self):
        return self.title
