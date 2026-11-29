from django.utils import timezone
from rest_framework import serializers

from apps.core.resources import ResourceSerializer, ResourceViewSet, Step
from apps.core.units import AREA, BRANCH, one_unit_rule

from .models import Meeting

CHANGE = "meetings.change_meeting"


class MeetingSerializer(ResourceSerializer):
    unit_name = serializers.CharField(read_only=True)
    status_name = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Meeting
        fields = ["id", "title", "starts_at", "venue", "electoral_area", "branch", "unit_name", "agenda",
                  "minutes", "attendance_count", "status", "status_name", "actions"]  # fmt: skip
        read_only_fields = ["status"]

    def validate(self, attrs):
        one_unit_rule(attrs, self.instance)
        return attrs


def _status(value):
    def run(view, obj, comment):
        obj.status = value
        obj.save(update_fields=["status", "updated_at"])

    return run


class MeetingViewSet(ResourceViewSet):
    model = Meeting
    serializer_class = MeetingSerializer
    area_lookup = AREA
    branch_lookup = BRANCH
    search_in = ("title", "venue")
    filter_on = ("status", "branch", "electoral_area")
    steps = {
        "held": Step(
            "Mark as held", CHANGE, _status(Meeting.Status.HELD),
            when=lambda u, m: m.status == Meeting.Status.SCHEDULED and m.starts_at <= timezone.now(),
        ),
        "cancel": Step(
            "Cancel meeting", CHANGE, _status(Meeting.Status.CANCELLED),
            when=lambda u, m: m.status == Meeting.Status.SCHEDULED,
        ),
    }  # fmt: skip

    def base_queryset(self):
        return Meeting.objects.select_related("branch", "electoral_area")
