from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from apps.core.models import Language, Translation
from apps.core.resources import ResourceSerializer, ResourceViewSet, Step
from apps.core.slugs import unique_slug

from .models import Event, EventRegistration, EventTranslation

PUBLISH = "events.publish_event"


class EventSerializer(ResourceSerializer):
    status_name = serializers.CharField(source="get_status_display", read_only=True)
    registered = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = ["id", "title", "slug", "starts_at", "ends_at", "venue", "electoral_area", "organizer",
                  "contact_phone", "cover", "registration_enabled", "capacity", "status", "status_name",
                  "report_headcount", "report_summary", "registered", "actions"]  # fmt: skip
        read_only_fields = ["slug", "status"]

    def get_registered(self, obj) -> int:
        return obj.registrations.count()

    def validate(self, attrs):
        def current(name):
            return attrs.get(name, getattr(self.instance, name, None))

        if current("ends_at") and current("ends_at") < current("starts_at"):
            raise serializers.ValidationError({"ends_at": "The end cannot be before the start."})
        return attrs


class EventRegistrationSerializer(ResourceSerializer):
    class Meta:
        model = EventRegistration
        fields = ["id", "event", "full_name", "phone", "created_at", "actions"]


def _status(value):
    def run(view, obj, comment):
        obj.status = value
        obj.save(update_fields=["status", "updated_at"])

    return run


def _approved_english(obj) -> bool:
    return obj.translation_set.filter(language=Language.ENGLISH, status=Translation.Status.APPROVED).exists()


class EventViewSet(ResourceViewSet):
    model = Event
    serializer_class = EventSerializer
    search_in = ("title", "venue")
    filter_on = ("status",)
    translation_model = EventTranslation
    translation_fields = ("title", "summary", "description")
    required_translation_fields = ("title", "description")
    approve_perm = PUBLISH
    allow_self_approval = True  # events are published by the Communications team itself
    steps = {
        "publish": Step(
            "Publish",
            PUBLISH,
            _status(Event.Status.PUBLISHED),
            when=lambda u, o: (
                o.status in (Event.Status.DRAFT, Event.Status.CANCELLED) and _approved_english(o)
            ),
        ),
        "complete": Step(
            "Mark as completed",
            PUBLISH,
            _status(Event.Status.COMPLETED),
            when=lambda u, o: o.status == Event.Status.PUBLISHED and o.starts_at <= timezone.now(),
        ),
        "cancel": Step(
            "Cancel event",
            PUBLISH,
            _status(Event.Status.CANCELLED),
            when=lambda u, o: o.status == Event.Status.PUBLISHED,
        ),
    }

    def perform_create(self, serializer):
        serializer.validated_data["slug"] = unique_slug(Event, serializer.validated_data["title"])
        super().perform_create(serializer)


class EventRegistrationViewSet(ResourceViewSet):
    """Who registered. Reading and removal only."""

    model = EventRegistration
    serializer_class = EventRegistrationSerializer
    http_method_names = ["get", "delete", "head", "options"]
    filter_on = ("event",)
    search_in = ("full_name", "phone")
    allow_delete = True

    def filter_queryset(self, queryset):
        if self.action == "list" and not self.request.query_params.get("event"):
            raise ValidationError({"event": ["Choose an event."]})
        return super().filter_queryset(queryset)
