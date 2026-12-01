from django.db import models
from django.db.models import Q

from apps.core.files import upload_path
from apps.core.models import BaseModel

# Leadership portraits live in this album. The public gallery never lists it, even if it is switched on.
PORTRAITS_ALBUM = "Branch executive portraits (do not show on website)"


class Album(BaseModel):
    title = models.CharField(max_length=150)
    title_dag = models.CharField("title (Dagbani)", max_length=150, blank=True)
    description = models.CharField(max_length=500, blank=True)
    is_public = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class MediaAsset(BaseModel):
    class Kind(models.TextChoices):
        IMAGE = "image", "Photo"
        VIDEO = "video", "Video link"

    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.IMAGE)
    title = models.CharField(max_length=150)
    caption = models.CharField(max_length=300, blank=True)
    caption_dag = models.CharField("caption (Dagbani)", max_length=300, blank=True)
    album = models.ForeignKey(Album, null=True, blank=True, on_delete=models.PROTECT, related_name="assets")
    file = models.FileField(upload_to=upload_path, blank=True)
    video_url = models.URLField(blank=True)
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    is_public = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        permissions = [("publish_mediaasset", "Can show media and albums on the public website")]
        constraints = [
            models.CheckConstraint(
                condition=(Q(kind="image") & ~Q(file="")) | (Q(kind="video") & ~Q(video_url="")),
                name="media_has_its_content",
            )
        ]

    def __str__(self):
        return self.title
