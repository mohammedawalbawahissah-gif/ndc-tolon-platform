from django.db import models

from apps.core.models import BaseModel
from apps.core.units import ONE_UNIT_AT_MOST, UnitScoped


class Notice(UnitScoped, BaseModel):
    """An internal message to officers. Not sent by SMS or email."""

    title = models.CharField(max_length=200)
    body = models.TextField()
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.CheckConstraint(condition=ONE_UNIT_AT_MOST, name="notice_one_unit")]

    def __str__(self):
        return self.title
