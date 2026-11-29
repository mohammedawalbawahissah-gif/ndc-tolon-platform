"""Short value/label lists for portal forms. Each is permission-checked and scoped."""

from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.models import RoleGrant
from apps.access.services import _in_force, has_permission_anywhere, scope_q
from apps.accounts.models import User
from apps.media_library.models import Album, MediaAsset
from apps.organization.models import Branch, Constituency, ElectoralArea, Position
from apps.publications.models import Category


class OptionSerializer(serializers.Serializer):
    value = serializers.CharField()
    label = serializers.CharField()


def options(queryset, label=str):
    return [{"value": str(obj.pk), "label": label(obj)} for obj in queryset[:500]]


def person(user) -> str:
    return user.get_full_name() or user.email or user.phone or ""


def areas(user):
    q = scope_q(user, "organization.view_electoralarea", area="pk")
    return options(ElectoralArea.objects.filter(q, is_active=True))


def branches(user):
    q = scope_q(user, "organization.view_branch", area="electoral_area_id", branch="pk")
    return options(
        Branch.objects.filter(q, is_active=True).select_related("electoral_area"),
        lambda b: f"{b.name} ({b.electoral_area.name})",
    )


def officers(user):
    """Officers who currently hold a role."""
    holders = RoleGrant.objects.filter(_in_force()).values("user_id")
    return options(User.objects.filter(Q(pk__in=holders), is_active=True).order_by("first_name"), person)


# kind: (permissions, any of which allows it; builder)
LOOKUPS = {
    "constituencies": (
        ["organization.view_constituency"],
        lambda u: options(Constituency.objects.all()),
    ),
    "areas": (["organization.view_electoralarea"], areas),
    "branches": (["organization.view_branch"], branches),
    "positions": (
        ["organization.view_position", "leadership.add_leaderassignment"],
        lambda u: options(
            Position.objects.filter(is_active=True), lambda p: f"{p.title} ({p.get_level_display()})"
        ),
    ),
    "categories": (["publications.view_publication"], lambda u: options(Category.objects.all())),
    "photos": (
        ["media_library.view_mediaasset"],
        lambda u: options(
            MediaAsset.objects.filter(kind="image"),
            lambda a: a.title if a.is_public else f"{a.title} (not yet shown publicly)",
        ),
    ),
    "albums": (["media_library.view_album"], lambda u: options(Album.objects.all())),
    "officers": (["tasks.add_task", "contact.change_enquiry"], officers),
}


class LookupView(APIView):
    @extend_schema(responses=OptionSerializer(many=True))
    def get(self, request, kind):
        if kind not in LOOKUPS:
            raise NotFound()
        perms, build = LOOKUPS[kind]
        if not any(has_permission_anywhere(request.user, p) for p in perms):
            raise PermissionDenied()
        return Response(build(request.user))
