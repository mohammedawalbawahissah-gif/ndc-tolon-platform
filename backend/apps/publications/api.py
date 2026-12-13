from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from apps.core.models import Language, Translation
from apps.core.resources import ResourceSerializer, ResourceViewSet, Step
from apps.core.slugs import unique_slug
from apps.notifications.services import notify_permission

from .models import (
    Category,
    Publication,
    PublicationTranslation,
    SitePage,
    SitePageTranslation,
    SiteProfile,
)

APPROVE = "publications.approve_publication"


def has_approved_english(obj) -> bool:
    return obj.translation_set.filter(language=Language.ENGLISH, status=Translation.Status.APPROVED).exists()


class CategorySerializer(ResourceSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "name_dag", "slug", "actions"]
        read_only_fields = ["slug"]


class PublicationSerializer(ResourceSerializer):
    type_name = serializers.CharField(source="get_type_display", read_only=True)
    status_name = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Publication
        fields = ["id", "type", "type_name", "title", "slug", "category", "cover", "publish_at",
                  "banner_until", "status", "status_name", "created_at", "actions"]  # fmt: skip
        read_only_fields = ["slug", "status"]


class SitePageSerializer(ResourceSerializer):
    title = serializers.CharField(source="get_key_display", read_only=True)

    class Meta:
        model = SitePage
        fields = ["id", "key", "title", "actions"]
        read_only_fields = ["key"]


class SiteProfileSerializer(ResourceSerializer):
    title = serializers.SerializerMethodField()

    class Meta:
        model = SiteProfile
        fields = ["id", "title", "phone", "email", "office_address", "office_hours", "facebook_url", "x_url",
                  "instagram_url", "tiktok_url", "youtube_url", "whatsapp_url", "actions"]  # fmt: skip

    def get_title(self, obj) -> str:
        return str(obj)


def _publish(view, obj, comment):
    obj.status = Publication.Status.PUBLISHED
    obj.publish_at = obj.publish_at or timezone.now()
    obj.published_by = view.request.user
    obj.save(update_fields=["status", "publish_at", "published_by", "updated_at"])


def _withdraw(view, obj, comment):
    obj.status = Publication.Status.WITHDRAWN
    obj.save(update_fields=["status", "updated_at"])


class CategoryViewSet(ResourceViewSet):
    model = Category
    serializer_class = CategorySerializer

    def perform_create(self, serializer):
        serializer.validated_data["slug"] = unique_slug(Category, serializer.validated_data["name"])
        super().perform_create(serializer)


class PublicationViewSet(ResourceViewSet):
    model = Publication
    serializer_class = PublicationSerializer
    search_in = ("title",)
    filter_on = ("type", "status", "category")
    translation_model = PublicationTranslation
    translation_fields = ("title", "summary", "body")
    required_translation_fields = ("title", "body")
    approve_perm = APPROVE
    approver_edits_stay_live = True
    steps = {
        "publish": Step(
            "Publish",
            APPROVE,
            _publish,
            when=lambda u, o: o.status != Publication.Status.PUBLISHED and has_approved_english(o),
        ),
        "withdraw": Step(
            "Withdraw from website",
            APPROVE,
            _withdraw,
            when=lambda u, o: o.status == Publication.Status.PUBLISHED,
        ),
    }

    def perform_create(self, serializer):
        serializer.validated_data["slug"] = unique_slug(Publication, serializer.validated_data["title"])
        super().perform_create(serializer)

    def check_editable(self, obj):
        # Dates and pictures of a live item affect the public, so approvers only.
        if obj.status == Publication.Status.PUBLISHED and not self.may(APPROVE, obj):
            raise ValidationError({"non_field_errors": ["Only an approver can change a published item."]})

    def on_translation_submitted(self, obj, translation):
        notify_permission(
            APPROVE,
            f"Wording waiting for approval: {obj.title}",
            f"/portal/publications/{obj.pk}",
            exclude=self.request.user,
        )


class SitePageViewSet(ResourceViewSet):
    model = SitePage
    serializer_class = SitePageSerializer
    http_method_names = ["get", "put", "post", "head", "options"]
    translation_model = SitePageTranslation
    translation_fields = ("title", "body")
    required_translation_fields = ("title", "body")
    approve_perm = APPROVE

    def create(self, request, *args, **kwargs):
        from rest_framework.exceptions import MethodNotAllowed

        raise MethodNotAllowed("POST")

    def records(self):
        for key in SitePage.Key.values:
            SitePage.objects.get_or_create(key=key)
        return super().records()

    def on_translation_submitted(self, obj, translation):
        notify_permission(
            APPROVE, f"Page waiting for approval: {obj}", f"/portal/pages/{obj.pk}", exclude=self.request.user
        )


class SiteProfileViewSet(ResourceViewSet):
    model = SiteProfile
    serializer_class = SiteProfileSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def records(self):
        SiteProfile.objects.get_or_create(key="main")
        return super().records()
