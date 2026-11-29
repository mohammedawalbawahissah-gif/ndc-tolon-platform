from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers

from apps.core.resources import ResourceSerializer, ResourceViewSet, Step

from .models import LeaderAssignment, LeaderProfile, LeaderTranslation


def current_assignments(prefix: str = "") -> Q:
    return Q(**{f"{prefix}ends_on__isnull": True}) | Q(**{f"{prefix}ends_on__gte": timezone.localdate()})


class LeaderSerializer(ResourceSerializer):
    status_name = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = LeaderProfile
        fields = ["id", "full_name", "photo", "public_phone", "public_email", "order", "status",
                  "status_name", "actions"]  # fmt: skip
        read_only_fields = ["status"]


class LeaderAssignmentSerializer(ResourceSerializer):
    position_title = serializers.CharField(source="position.title", read_only=True)
    unit_name = serializers.SerializerMethodField()

    class Meta:
        model = LeaderAssignment
        fields = ["id", "leader", "position", "position_title", "electoral_area", "branch", "unit_name",
                  "starts_on", "ends_on", "actions"]  # fmt: skip

    def get_unit_name(self, obj) -> str:
        return getattr(obj.branch or obj.electoral_area, "name", "Constituency")

    def validate(self, attrs):
        def current(name):
            return attrs.get(name, getattr(self.instance, name, None))

        draft = LeaderAssignment(
            position=current("position"),
            electoral_area=current("electoral_area"),
            branch=current("branch"),
        )
        try:
            draft.clean_unit()
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"position": exc.messages}) from exc
        if current("starts_on") and current("ends_on") and current("ends_on") < current("starts_on"):
            raise serializers.ValidationError({"ends_on": "The end cannot be before the start."})
        return attrs


def _set_status(value):
    def run(view, obj, comment):
        obj.status = value
        obj.save(update_fields=["status", "updated_at"])

    return run


class LeaderViewSet(ResourceViewSet):
    model = LeaderProfile
    serializer_class = LeaderSerializer
    search_in = ("full_name",)
    filter_on = ("status",)
    translation_model = LeaderTranslation
    translation_fields = ("biography",)
    required_translation_fields = ("biography",)
    approve_perm = "leadership.approve_leaderprofile"
    steps = {
        "publish": Step(
            "Publish profile",
            "leadership.approve_leaderprofile",
            _set_status(LeaderProfile.Status.PUBLISHED),
            when=lambda u, o: o.status != LeaderProfile.Status.PUBLISHED,
        ),
        "withdraw": Step(
            "Remove from website",
            "leadership.approve_leaderprofile",
            _set_status(LeaderProfile.Status.DRAFT),
            when=lambda u, o: o.status == LeaderProfile.Status.PUBLISHED,
        ),
    }


class LeaderAssignmentViewSet(ResourceViewSet):
    model = LeaderAssignment
    serializer_class = LeaderAssignmentSerializer
    filter_on = ("leader",)
    allow_delete = True

    def base_queryset(self):
        return LeaderAssignment.objects.select_related("position", "electoral_area", "branch")
