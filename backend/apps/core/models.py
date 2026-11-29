import uuid

from django.conf import settings
from django.db import models


class BaseModel(models.Model):
    """UUID key, timestamps and author for every domain record."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="+",
    )

    class Meta:
        abstract = True


class Language(models.TextChoices):
    ENGLISH = "en", "English"
    DAGBANI = "dag", "Dagbani"


class Translation(BaseModel):
    """Public wording in one language. Only approved wording is ever published."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        IN_REVIEW = "in_review", "Waiting for review"
        APPROVED = "approved", "Approved"

    language = models.CharField(max_length=3, choices=Language.choices)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    review_comment = models.CharField(max_length=500, blank=True)

    class Meta:
        abstract = True
        ordering = ["language"]
        constraints = [
            models.UniqueConstraint(
                fields=["parent", "language"], name="%(app_label)s_%(class)s_one_per_lang"
            )
        ]


class RateHit(models.Model):
    """Counts anonymous submissions so public forms cannot be flooded."""

    key = models.CharField(max_length=80, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
