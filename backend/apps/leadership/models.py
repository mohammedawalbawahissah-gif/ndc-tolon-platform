from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import BaseModel, Translation
from apps.organization.models import Branch, ElectoralArea, Level, Position


class LeaderProfile(BaseModel):
    """Public profile of an office holder. It gives no system access."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Not published"
        PUBLISHED = "published", "Published"

    full_name = models.CharField(max_length=150)
    photo = models.ForeignKey(
        "media_library.MediaAsset", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    public_phone = models.CharField(max_length=30, blank=True)
    public_email = models.EmailField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)

    class Meta:
        ordering = ["order", "full_name"]
        permissions = [("approve_leaderprofile", "Can publish leader profiles")]

    def __str__(self):
        return self.full_name


class LeaderAssignment(BaseModel):
    leader = models.ForeignKey(LeaderProfile, on_delete=models.CASCADE, related_name="assignments")
    position = models.ForeignKey(Position, on_delete=models.PROTECT, related_name="+")
    electoral_area = models.ForeignKey(
        ElectoralArea, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    branch = models.ForeignKey(Branch, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    starts_on = models.DateField(null=True, blank=True)
    ends_on = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["position__level", "position__order"]

    def clean_unit(self):
        expected = {
            Level.CONSTITUENCY: (False, False),
            Level.ELECTORAL_AREA: (True, False),
            Level.BRANCH: (False, True),
        }[self.position.level]
        if (self.electoral_area_id is not None, self.branch_id is not None) != expected:
            raise ValidationError(f"This position is held at {self.position.get_level_display()} level.")


class LeaderTranslation(Translation):
    parent = models.ForeignKey(LeaderProfile, on_delete=models.CASCADE, related_name="translation_set")
    biography = models.TextField()

    class Meta(Translation.Meta):
        pass
