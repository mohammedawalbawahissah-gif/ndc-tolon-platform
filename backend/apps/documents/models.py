from django.conf import settings
from django.db import models

from apps.core.files import upload_path
from apps.core.models import BaseModel
from apps.core.units import ONE_UNIT_AT_MOST, UnitScoped


class Document(UnitScoped, BaseModel):
    class Category(models.TextChoices):
        MINUTES = "minutes", "Minutes"
        REPORT = "report", "Report"
        LETTER = "letter", "Letter"
        POLICY = "policy", "Rules and guidelines"
        PLAN = "plan", "Plan"
        OTHER = "other", "Other"

    class Confidentiality(models.TextChoices):
        INTERNAL = "internal", "Internal"
        RESTRICTED = "restricted", "Restricted"

    title = models.CharField(max_length=200)
    category = models.CharField(max_length=10, choices=Category.choices)
    confidentiality = models.CharField(
        max_length=12, choices=Confidentiality.choices, default=Confidentiality.INTERNAL
    )

    class Meta:
        ordering = ["-created_at"]
        permissions = [("view_restricted_document", "Can open restricted documents")]
        constraints = [models.CheckConstraint(condition=ONE_UNIT_AT_MOST, name="document_one_unit")]

    def __str__(self):
        return self.title


class DocumentVersion(models.Model):
    """Earlier versions are kept. Nothing is overwritten."""

    document = models.ForeignKey(Document, on_delete=models.PROTECT, related_name="versions")
    number = models.PositiveIntegerField()
    file = models.FileField(upload_to=upload_path)
    original_name = models.CharField(max_length=200)
    size = models.PositiveIntegerField()
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-number"]
        constraints = [models.UniqueConstraint(fields=["document", "number"], name="document_version_number")]
