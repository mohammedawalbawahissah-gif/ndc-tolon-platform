"""Explicit shapes for public data: nothing is exposed unless it is listed here."""

from rest_framework import serializers

from apps.core.models import Language


class LocalisedSerializer(serializers.Serializer):
    language = serializers.CharField(help_text="Language actually returned")
    is_fallback = serializers.BooleanField()


class CardSerializer(LocalisedSerializer):
    slug = serializers.CharField()
    type = serializers.CharField()
    title = serializers.CharField()
    summary = serializers.CharField(allow_blank=True)
    category = serializers.CharField(allow_null=True)
    published_at = serializers.DateTimeField()
    cover_url = serializers.CharField(allow_null=True)


class ArticleSerializer(CardSerializer):
    body = serializers.CharField()
    available_languages = serializers.ListField(child=serializers.CharField())


class PageSerializer(LocalisedSerializer):
    key = serializers.CharField()
    title = serializers.CharField()
    body = serializers.CharField()


class SiteSerializer(serializers.Serializer):
    phone = serializers.CharField(allow_blank=True)
    email = serializers.CharField(allow_blank=True)
    office_address = serializers.CharField(allow_blank=True)
    office_hours = serializers.CharField(allow_blank=True)
    facebook_url = serializers.CharField(allow_blank=True)
    x_url = serializers.CharField(allow_blank=True)
    instagram_url = serializers.CharField(allow_blank=True)
    tiktok_url = serializers.CharField(allow_blank=True)
    youtube_url = serializers.CharField(allow_blank=True)
    whatsapp_url = serializers.CharField(allow_blank=True)
    announcements = CardSerializer(many=True)


class PublicCategorySerializer(serializers.Serializer):
    slug = serializers.CharField()
    name = serializers.CharField()


class PublicOfficeSerializer(serializers.Serializer):
    position = serializers.CharField()
    portfolio = serializers.CharField(allow_blank=True)
    level = serializers.CharField()
    unit = serializers.CharField(allow_null=True)
    unit_slug = serializers.CharField(allow_null=True)
    area = serializers.CharField(allow_null=True)


class PublicPersonSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    full_name = serializers.CharField()
    photo_url = serializers.CharField(allow_null=True)
    biography = serializers.CharField(allow_blank=True)
    language = serializers.CharField()
    is_fallback = serializers.BooleanField()
    public_phone = serializers.CharField(allow_blank=True)
    public_email = serializers.CharField(allow_blank=True)


class PublicLeaderSerializer(PublicPersonSerializer, PublicOfficeSerializer):
    """One row of a list: a person and one office they hold."""


class PublicProfileSerializer(PublicPersonSerializer):
    offices = PublicOfficeSerializer(many=True)


class EventCardSerializer(LocalisedSerializer):
    slug = serializers.CharField()
    title = serializers.CharField()
    summary = serializers.CharField(allow_blank=True)
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField(allow_null=True)
    venue = serializers.CharField()
    electoral_area = serializers.CharField(allow_null=True)
    state = serializers.ChoiceField(["upcoming", "ongoing", "completed", "cancelled"])
    cover_url = serializers.CharField(allow_null=True)


class PublicEventSerializer(EventCardSerializer):
    description = serializers.CharField()
    organizer = serializers.CharField(allow_blank=True)
    contact_phone = serializers.CharField(allow_blank=True)
    registration_open = serializers.BooleanField()


class UnitSerializer(serializers.Serializer):
    slug = serializers.CharField()
    name = serializers.CharField()
    code = serializers.CharField(allow_blank=True)
    latitude = serializers.DecimalField(max_digits=9, decimal_places=6, allow_null=True)
    longitude = serializers.DecimalField(max_digits=9, decimal_places=6, allow_null=True)


class AreaSerializer(UnitSerializer):
    branches = UnitSerializer(many=True)


class AreaDetailSerializer(AreaSerializer):
    leaders = PublicLeaderSerializer(many=True)


class BranchDetailSerializer(UnitSerializer):
    area_slug = serializers.CharField()
    area_name = serializers.CharField()
    leaders = PublicLeaderSerializer(many=True)


class PublicAssetSerializer(serializers.Serializer):
    kind = serializers.CharField()
    title = serializers.CharField()
    caption = serializers.CharField(allow_blank=True)
    url = serializers.CharField()
    width = serializers.IntegerField(allow_null=True)
    height = serializers.IntegerField(allow_null=True)


class PublicAlbumSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()
    count = serializers.IntegerField()


class GallerySerializer(serializers.Serializer):
    albums = PublicAlbumSerializer(many=True)
    items = PublicAssetSerializer(many=True)


class EnquiryInSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(["enquiry", "feedback"])
    category = serializers.ChoiceField(["general", "membership", "events", "media", "privacy", "other"])
    name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=30, required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    message = serializers.CharField(max_length=3000)
    consent = serializers.BooleanField()
    language = serializers.ChoiceField(Language.choices, required=False, default="en")
    website = serializers.CharField(required=False, allow_blank=True, help_text="Leave empty (spam trap)")


class RegistrationInSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    phone = serializers.CharField(max_length=30)
    consent = serializers.BooleanField()
    website = serializers.CharField(required=False, allow_blank=True)


class ReceivedSerializer(serializers.Serializer):
    received = serializers.BooleanField()
