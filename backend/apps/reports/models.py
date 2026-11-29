from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel
from apps.core.units import UnitScoped


class ActivityReport(UnitScoped, BaseModel):
    """A monthly report from a Branch or an Electoral Area."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        UNDER_REVIEW = "under_review", "Under review"
        REVISION_REQUIRED = "revision_required", "Revision required"
        APPROVED = "approved", "Approved"

    EDITABLE = (Status.DRAFT, Status.REVISION_REQUIRED)

    period = models.DateField("month reported on")
    title = models.CharField(max_length=200)
    activities = models.TextField()
    challenges = models.TextField(blank=True)
    plans = models.TextField("plans for next month", blank=True)
    attendance = models.PositiveIntegerField("total attendance at meetings", null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    review_comment = models.CharField(max_length=1000, blank=True)

    class Meta:
        ordering = ["-period", "-created_at"]
        permissions = [("review_activityreport", "Can review and approve reports")]
        constraints = [
            models.CheckConstraint(
                condition=Q(electoral_area__isnull=True, branch__isnull=False)
                | Q(electoral_area__isnull=False, branch__isnull=True),
                name="report_has_exactly_one_unit",
            ),
            models.UniqueConstraint(
                fields=["branch", "period"], condition=Q(branch__isnull=False), name="one_branch_report"
            ),
            models.UniqueConstraint(
                fields=["electoral_area", "period"],
                condition=Q(electoral_area__isnull=False),
                name="one_area_report",
            ),
        ]

    def __str__(self):
        return self.title


class ReportTransition(models.Model):
    report = models.ForeignKey(ActivityReport, on_delete=models.CASCADE, related_name="history")
    from_status = models.CharField(max_length=20)
    to_status = models.CharField(max_length=20)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    comment = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
