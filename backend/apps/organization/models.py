from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower

from apps.core.models import BaseModel


class Level(models.TextChoices):
    CONSTITUENCY = "constituency", "Constituency"
    ELECTORAL_AREA = "electoral_area", "Electoral Area"
    BRANCH = "branch", "Branch"


class Constituency(BaseModel):
    name = models.CharField(max_length=150, unique=True)
    slug = models.SlugField(max_length=160, unique=True)

    class Meta:
        verbose_name_plural = "constituencies"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Unit(BaseModel):
    """Common fields for Electoral Areas and Branches. Deactivate, never delete."""

    name = models.CharField(max_length=150)
    code = models.CharField(max_length=30, blank=True)
    slug = models.SlugField(max_length=160, unique=True)
    is_active = models.BooleanField(default=True)
    # Left empty until verified coordinates are supplied.
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    coordinates_verified = models.BooleanField(default=False)

    class Meta:
        abstract = True
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(latitude__isnull=True, longitude__isnull=True)
                | Q(latitude__isnull=False, longitude__isnull=False),
                name="%(class)s_coordinates_both_or_neither",
            ),
        ]

    def __str__(self):
        return self.name


class ElectoralArea(Unit):
    constituency = models.ForeignKey(Constituency, on_delete=models.PROTECT, related_name="electoral_areas")

    class Meta(Unit.Meta):
        constraints = [
            *Unit.Meta.constraints,
            models.UniqueConstraint(Lower("name"), "constituency", name="area_name_unique"),
        ]


class Branch(Unit):
    electoral_area = models.ForeignKey(ElectoralArea, on_delete=models.PROTECT, related_name="branches")

    class Meta(Unit.Meta):
        verbose_name_plural = "branches"
        constraints = [
            *Unit.Meta.constraints,
            models.UniqueConstraint(Lower("name"), "electoral_area", name="branch_name_unique"),
        ]


class Position(BaseModel):
    """An official title. Holding one grants no system access."""

    title = models.CharField(max_length=150)
    level = models.CharField(max_length=20, choices=Level.choices)
    portfolio = models.CharField(max_length=150, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["level", "order", "title"]
        constraints = [models.UniqueConstraint(Lower("title"), "level", name="position_title_unique")]

    def __str__(self):
        return self.title
