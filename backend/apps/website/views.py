"""The public website's data. Every query starts from approved, published, public records."""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Prefetch, Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers as drf
from rest_framework.response import Response

from apps.accounts.identifiers import normalize_phone
from apps.contact.models import Enquiry
from apps.core import net
from apps.core.files import serve
from apps.core.models import Language, Translation
from apps.core.public_base import PublicView
from apps.core.resources import pick_translation
from apps.events.models import Event, EventRegistration, EventTranslation
from apps.leadership.api import current_assignments
from apps.leadership.models import LeaderAssignment, LeaderProfile
from apps.media_library.api import public_file_url
from apps.media_library.models import PORTRAITS_ALBUM, Album, MediaAsset
from apps.notifications.services import notify_permission
from apps.organization.models import Branch, ElectoralArea
from apps.publications.models import (
    Category,
    Publication,
    PublicationTranslation,
    SitePage,
    SiteProfile,
)

from . import serializers as out

LANG = OpenApiParameter("lang", str, enum=Language.values)
PAGE_SIZE = 12
APPROVED = Translation.Status.APPROVED


def _approved_english(model):
    return Exists(model.objects.filter(parent=OuterRef("pk"), language=Language.ENGLISH, status=APPROVED))


def _local(translations, language):
    chosen, available = pick_translation(translations, language)
    if chosen is None:
        return None
    return chosen, {"language": chosen.language, "is_fallback": chosen.language != language}, available


def published_publications():
    return (
        Publication.objects.filter(
            _approved_english(PublicationTranslation),
            status=Publication.Status.PUBLISHED,
            publish_at__lte=timezone.now(),
        )
        .select_related("category", "cover")
        .prefetch_related("translation_set")
        .order_by("-publish_at")
    )


def publication_data(item, language, *, full=False):
    chosen, meta, available = _local(item.translation_set.all(), language)
    category = None
    if item.category:
        category = (language == Language.DAGBANI and item.category.name_dag) or item.category.name
    data = {
        **meta,
        "slug": item.slug,
        "type": item.type,
        "title": chosen.title,
        "summary": chosen.summary,
        "category": category,
        "published_at": item.publish_at,
        "cover_url": public_file_url(item.cover),
    }
    if full:
        data |= {"body": chosen.body, "available_languages": available}
    return data


def paginate(request, queryset, build):
    try:
        page = max(int(request.query_params.get("page", 1)), 1)
    except ValueError:
        page = 1
    start = (page - 1) * PAGE_SIZE
    total = queryset.count()
    return Response(
        {
            "count": total,
            "page": page,
            "pages": max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1),
            "results": [build(item) for item in queryset[start : start + PAGE_SIZE]],
        }
    )


def paged(item):
    name = item.__name__.replace("Serializer", "Page")
    return type(
        name,
        (drf.Serializer,),
        {
            "count": drf.IntegerField(),
            "page": drf.IntegerField(),
            "pages": drf.IntegerField(),
            "results": item(many=True),
        },
    )


class SiteView(PublicView):
    @extend_schema(parameters=[LANG], responses=out.SiteSerializer)
    def get(self, request):
        profile = SiteProfile.objects.filter(key="main").first() or SiteProfile()
        banner = published_publications().filter(
            type=Publication.Type.ANNOUNCEMENT, banner_until__gte=timezone.now()
        )[:3]
        fields = [f for f in out.SiteSerializer().fields if f != "announcements"]
        data = {name: getattr(profile, name) for name in fields}
        data["announcements"] = [publication_data(item, self.language) for item in banner]
        return Response(data)


class PageView(PublicView):
    @extend_schema(parameters=[LANG], responses=out.PageSerializer)
    def get(self, request, key):
        page = get_object_or_404(SitePage, key=key)
        local = _local(page.translation_set.all(), self.language)
        if local is None:
            raise Http404
        chosen, meta, _ = local
        return Response({**meta, "key": page.key, "title": chosen.title, "body": chosen.body})


class CategoriesView(PublicView):
    @extend_schema(parameters=[LANG], responses=out.PublicCategorySerializer(many=True))
    def get(self, request):
        dag = self.language == Language.DAGBANI
        return Response(
            [{"slug": c.slug, "name": (dag and c.name_dag) or c.name} for c in Category.objects.all()]
        )


class PublicationsView(PublicView):
    @extend_schema(
        operation_id="public_publications_list",
        parameters=[LANG, OpenApiParameter("type", str), OpenApiParameter("category", str),
                    OpenApiParameter("page", int)],
        responses=paged(out.CardSerializer),
    )  # fmt: skip
    def get(self, request):
        items = published_publications()
        if request.query_params.get("type"):
            items = items.filter(type=request.query_params["type"])
        if request.query_params.get("category"):
            items = items.filter(category__slug=request.query_params["category"])
        return paginate(request, items, lambda item: publication_data(item, self.language))


class PublicationView(PublicView):
    @extend_schema(parameters=[LANG], responses=out.ArticleSerializer)
    def get(self, request, slug):
        item = get_object_or_404(published_publications(), slug=slug)
        return Response(publication_data(item, self.language, full=True))


def office_data(a) -> dict:
    unit = a.branch or a.electoral_area
    return {
        "position": a.position.title,
        "portfolio": a.position.portfolio,
        "level": a.position.level,
        "unit": unit.name if unit else None,
        # Branch names repeat across Electoral Areas, so the slug and Area tell them apart.
        "unit_slug": unit.slug if unit else None,
        # A hidden Area (for example one still waiting for its official name) is not shown.
        "area": a.branch.electoral_area.name if a.branch and a.branch.electoral_area.is_active else None,
    }


def public_assignments(**assignment_filter):
    return (
        LeaderAssignment.objects.filter(
            current_assignments(),
            leader__status=LeaderProfile.Status.PUBLISHED,
            **assignment_filter,
        )
        .select_related("leader", "leader__photo", "position", "electoral_area", "branch__electoral_area")
        .prefetch_related("leader__translation_set")
        .order_by("position__order", "leader__order", "leader__full_name")
    )


def leader_data(leader, language) -> dict:
    local = _local(leader.translation_set.all(), language)
    return {
        "id": leader.pk,
        "full_name": leader.full_name,
        "photo_url": public_file_url(leader.photo),
        "biography": local[0].biography if local else "",
        "language": local[0].language if local else language,
        "is_fallback": bool(local) and local[1]["is_fallback"],
        "public_phone": leader.public_phone,
        "public_email": leader.public_email,
    }


def leader_rows(language, **assignment_filter):
    return [
        {**leader_data(a.leader, language), **office_data(a)} for a in public_assignments(**assignment_filter)
    ]


class LeadersView(PublicView):
    @extend_schema(
        parameters=[LANG, OpenApiParameter("level", str)], responses=out.PublicLeaderSerializer(many=True)
    )
    def get(self, request):
        level = request.query_params.get("level", "constituency")
        return Response(leader_rows(self.language, position__level=level))


class LeaderView(PublicView):
    @extend_schema(
        operation_id="public_leader_profile", parameters=[LANG], responses=out.PublicProfileSerializer
    )
    def get(self, request, pk):
        # Someone who no longer holds an office has no public profile.
        assignments = list(public_assignments(leader_id=pk))
        if not assignments:
            raise Http404
        return Response(
            {
                **leader_data(assignments[0].leader, self.language),
                "offices": [office_data(a) for a in assignments],
            }
        )


def public_events():
    return (
        Event.objects.filter(
            _approved_english(EventTranslation),
            status__in=[Event.Status.PUBLISHED, Event.Status.COMPLETED, Event.Status.CANCELLED],
        )
        .select_related("cover", "electoral_area")
        .prefetch_related("translation_set")
    )


def event_state(event) -> str:
    now = timezone.now()
    if event.status in (Event.Status.CANCELLED, Event.Status.COMPLETED):
        return event.status
    if event.starts_at > now:
        return "upcoming"
    ends = event.ends_at or event.starts_at + timezone.timedelta(hours=6)
    return "ongoing" if ends >= now else "completed"


def registration_open(event) -> bool:
    if not event.registration_enabled or event_state(event) != "upcoming":
        return False
    return event.capacity is None or event.registrations.count() < event.capacity


def event_data(event, language, *, full=False):
    chosen, meta, _ = _local(event.translation_set.all(), language)
    data = {
        **meta,
        "slug": event.slug,
        "title": chosen.title,
        "summary": chosen.summary,
        "starts_at": event.starts_at,
        "ends_at": event.ends_at,
        "venue": event.venue,
        "electoral_area": getattr(event.electoral_area, "name", None),
        "state": event_state(event),
        "cover_url": public_file_url(event.cover),
    }
    if full:
        data |= {
            "description": chosen.description,
            "organizer": event.organizer,
            "contact_phone": event.contact_phone,
            "registration_open": registration_open(event),
        }
    return data


class EventsView(PublicView):
    @extend_schema(
        operation_id="public_events_list",
        parameters=[LANG, OpenApiParameter("when", str, enum=["upcoming", "past"]),
                    OpenApiParameter("page", int)],
        responses=paged(out.EventCardSerializer),
    )  # fmt: skip
    def get(self, request):
        today = timezone.now() - timezone.timedelta(hours=6)
        current = Q(ends_at__gte=timezone.now()) | Q(ends_at__isnull=True, starts_at__gte=today)
        if request.query_params.get("when") == "past":
            items = public_events().exclude(current).order_by("-starts_at")
        else:
            items = public_events().filter(current).exclude(status="completed").order_by("starts_at")
        return paginate(request, items, lambda e: event_data(e, self.language))


class EventView(PublicView):
    @extend_schema(parameters=[LANG], responses=out.PublicEventSerializer)
    def get(self, request, slug):
        event = get_object_or_404(public_events(), slug=slug)
        return Response(event_data(event, self.language, full=True))


def _received():
    return Response({"received": True}, status=201)


class RegisterView(PublicView):
    @extend_schema(request=out.RegistrationInSerializer, responses={201: out.ReceivedSerializer})
    def post(self, request, slug):
        data = out.RegistrationInSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        if values.get("website"):
            return _received()  # a bot filled the hidden field
        if not values["consent"]:
            raise drf.ValidationError({"consent": ["Tick the box so that we may keep your details."]})
        try:
            phone = normalize_phone(values["phone"])
        except DjangoValidationError as exc:
            raise drf.ValidationError({"phone": exc.messages}) from exc
        if not phone:
            raise drf.ValidationError({"phone": ["Give a phone number."]})
        net.limit(request, "register", per_client=10, shared=300)
        with transaction.atomic():
            event = get_object_or_404(public_events().select_for_update(of=("self",)), slug=slug)
            if not registration_open(event):
                raise drf.ValidationError({"non_field_errors": ["Registration is closed."]})
            # Same answer whether or not the number was already there.
            EventRegistration.objects.get_or_create(
                event=event,
                phone=phone,
                defaults={"full_name": values["full_name"], "consent_given": True},
            )
        return _received()


class EnquiryView(PublicView):
    @extend_schema(request=out.EnquiryInSerializer, responses={201: out.ReceivedSerializer})
    def post(self, request):
        data = out.EnquiryInSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = dict(data.validated_data)
        if values.pop("website", ""):
            return _received()
        if not values.pop("consent"):
            raise drf.ValidationError({"consent": ["Tick the box so that we may keep your details."]})
        if not (values.get("phone") or values.get("email")):
            raise drf.ValidationError({"phone": ["Give a phone number or an email address."]})
        net.limit(request, "enquiry", per_client=5, shared=100)
        enquiry = Enquiry.objects.create(consent_given=True, **values)
        notify_permission(
            "contact.change_enquiry",
            "A new message arrived from the website",
            f"/portal/enquiries/{enquiry.pk}",
        )
        return _received()


def unit_data(unit):
    verified = unit.coordinates_verified
    return {
        "slug": unit.slug,
        "name": unit.name,
        "code": unit.code,
        "latitude": unit.latitude if verified else None,
        "longitude": unit.longitude if verified else None,
    }


def active_areas():
    return ElectoralArea.objects.filter(is_active=True).prefetch_related(
        Prefetch("branches", queryset=Branch.objects.filter(is_active=True), to_attr="active_branches")
    )


def area_data(area):
    return {**unit_data(area), "branches": [unit_data(b) for b in area.active_branches]}


class StructureView(PublicView):
    @extend_schema(responses=out.AreaSerializer(many=True))
    def get(self, request):
        return Response([area_data(a) for a in active_areas()])


class AreaView(PublicView):
    @extend_schema(parameters=[LANG], responses=out.AreaDetailSerializer)
    def get(self, request, slug):
        area = get_object_or_404(active_areas(), slug=slug)
        return Response({**area_data(area), "leaders": leader_rows(self.language, electoral_area=area)})


class BranchView(PublicView):
    @extend_schema(parameters=[LANG], responses=out.BranchDetailSerializer)
    def get(self, request, slug):
        branch = get_object_or_404(
            Branch.objects.select_related("electoral_area"),
            slug=slug,
            is_active=True,
            electoral_area__is_active=True,
        )
        return Response(
            {
                **unit_data(branch),
                "area_slug": branch.electoral_area.slug,
                "area_name": branch.electoral_area.name,
                "leaders": leader_rows(self.language, branch=branch),
            }
        )


class GalleryView(PublicView):
    @extend_schema(parameters=[LANG, OpenApiParameter("album", str)], responses=out.GallerySerializer)
    def get(self, request):
        dag = self.language == Language.DAGBANI
        assets = (
            MediaAsset.objects.filter(is_public=True)
            .filter(Q(album__isnull=True) | Q(album__is_public=True))
            .exclude(album__title=PORTRAITS_ALBUM)
        )
        albums = (
            Album.objects.filter(is_public=True)
            .exclude(title=PORTRAITS_ALBUM)
            .annotate(count=Count("assets", filter=Q(assets__is_public=True)))
        )
        album = request.query_params.get("album")
        if album:
            try:
                assets = assets.filter(album=album)
            except DjangoValidationError as exc:
                raise Http404 from exc
        return Response(
            {
                "albums": [
                    {"id": a.pk, "title": (dag and a.title_dag) or a.title, "count": a.count}
                    for a in albums
                    if a.count
                ],
                "items": [
                    {
                        "kind": a.kind,
                        "title": a.title,
                        "caption": (dag and a.caption_dag) or a.caption,
                        "url": public_file_url(a) if a.kind == "image" else a.video_url,
                        "width": a.width,
                        "height": a.height,
                    }
                    for a in assets[:60]
                ],
            }
        )


class FileView(PublicView):
    @extend_schema(responses={(200, "image/*"): bytes})
    def get(self, request, pk):
        asset = get_object_or_404(MediaAsset, pk=pk, is_public=True, kind=MediaAsset.Kind.IMAGE)
        return serve(asset.file, public=True)
