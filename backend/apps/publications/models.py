from django.db import models

from apps.core.models import BaseModel, Translation


class Category(BaseModel):
    name = models.CharField(max_length=80, unique=True)
    name_dag = models.CharField("name (Dagbani)", max_length=80, blank=True)
    slug = models.SlugField(max_length=90, unique=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Publication(BaseModel):
    class Type(models.TextChoices):
        NEWS = "news", "News"
        STATEMENT = "statement", "Statement"
        PRESS_RELEASE = "press_release", "Press release"
        ANNOUNCEMENT = "announcement", "Announcement"

    class Status(models.TextChoices):
        DRAFT = "draft", "Not published"
        PUBLISHED = "published", "Published"
        WITHDRAWN = "withdrawn", "Withdrawn"

    type = models.CharField(max_length=20, choices=Type.choices)
    title = models.CharField(max_length=200)  # working title, used in the portal
    slug = models.SlugField(max_length=90, unique=True)
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    cover = models.ForeignKey(
        "media_library.MediaAsset", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    publish_at = models.DateTimeField(null=True, blank=True, db_index=True)
    banner_until = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    published_by = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )

    class Meta:
        ordering = ["-created_at"]
        permissions = [("approve_publication", "Can approve wording and publish")]

    def __str__(self):
        return self.title


class PublicationTranslation(Translation):
    parent = models.ForeignKey(Publication, on_delete=models.CASCADE, related_name="translation_set")
    title = models.CharField(max_length=200)
    summary = models.CharField(max_length=500, blank=True)
    body = models.TextField()

    class Meta(Translation.Meta):
        pass


class SitePage(BaseModel):
    """Fixed pages of the website. The wording must be supplied and approved by the client."""

    class Key(models.TextChoices):
        ABOUT = "about", "About NDC Tolon"
        HISTORY = "history", "History"
        MISSION = "mission", "Mission and vision"
        OBJECTIVES = "objectives", "Objectives"
        PRIVACY = "privacy", "Privacy notice"

    key = models.CharField(max_length=20, choices=Key.choices, unique=True)

    class Meta:
        ordering = ["key"]

    def __str__(self):
        return self.get_key_display()


class SitePageTranslation(Translation):
    parent = models.ForeignKey(SitePage, on_delete=models.CASCADE, related_name="translation_set")
    title = models.CharField(max_length=200)
    body = models.TextField()

    class Meta(Translation.Meta):
        pass


class SiteProfile(BaseModel):
    """The one record of public contact details. Empty until supplied."""

    key = models.CharField(max_length=10, unique=True, default="main", editable=False)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    office_address = models.CharField(max_length=300, blank=True)
    office_hours = models.CharField(max_length=150, blank=True)
    facebook_url = models.URLField(blank=True)
    x_url = models.URLField("X (Twitter) URL", blank=True)
    instagram_url = models.URLField(blank=True)
    tiktok_url = models.URLField("TikTok URL", blank=True)
    youtube_url = models.URLField("YouTube URL", blank=True)
    whatsapp_url = models.URLField("WhatsApp channel URL", blank=True)

    def __str__(self):
        return "Public contact details"
