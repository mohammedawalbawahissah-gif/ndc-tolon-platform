from django.db import models


class PageView(models.Model):
    """A daily count per section of the website. No addresses, cookies or identifiers."""

    day = models.DateField()
    section = models.CharField(max_length=20)
    language = models.CharField(max_length=3)
    views = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-day", "section"]
        constraints = [
            models.UniqueConstraint(fields=["day", "section", "language"], name="pageview_once_per_day")
        ]
