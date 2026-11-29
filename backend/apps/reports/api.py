from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.core.resources import ResourceSerializer, ResourceViewSet, Step
from apps.core.units import AREA, BRANCH
from apps.notifications.services import notify, notify_permission

from .models import ActivityReport, ReportTransition

Status = ActivityReport.Status
REVIEW = "reports.review_activityreport"
CHANGE = "reports.change_activityreport"


class ReportSerializer(ResourceSerializer):
    status_name = serializers.CharField(source="get_status_display", read_only=True)
    unit_name = serializers.CharField(read_only=True)
    month = serializers.SerializerMethodField()
    editable = serializers.SerializerMethodField()

    class Meta:
        model = ActivityReport
        fields = ["id", "electoral_area", "branch", "unit_name", "period", "month", "title", "activities",
                  "challenges", "plans", "attendance", "status", "status_name", "review_comment",
                  "submitted_at", "editable", "actions"]  # fmt: skip
        read_only_fields = ["status", "review_comment", "submitted_at"]
        validators = []

    def get_month(self, obj) -> str:
        return obj.period.strftime("%B %Y")

    def get_editable(self, obj) -> bool:
        return obj.status in ActivityReport.EDITABLE

    def validate_period(self, value):
        value = value.replace(day=1)
        if value > timezone.localdate():
            raise serializers.ValidationError("This month has not started yet.")
        return value

    def validate(self, attrs):
        def current(name):
            return attrs.get(name, getattr(self.instance, name, None))

        area, branch = current("electoral_area"), current("branch")
        if (area is None) == (branch is None):
            raise serializers.ValidationError(
                {"branch": "Choose one Branch, or one Electoral Area for an area report."}
            )
        clash = ActivityReport.objects.filter(period=current("period"), electoral_area=area, branch=branch)
        if self.instance:
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():
            raise serializers.ValidationError({"period": "There is already a report for this month."})
        return attrs


class TransitionSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = ReportTransition
        fields = ["from_status", "to_status", "actor_name", "comment", "created_at"]

    def get_actor_name(self, row) -> str:
        return row.actor.get_full_name() or row.actor.email or row.actor.phone or ""


def move(to_status):
    def run(view, report, comment):
        user = view.request.user
        ReportTransition.objects.create(
            report=report, from_status=report.status, to_status=to_status, actor=user, comment=comment
        )
        report.status = to_status
        link = f"/portal/reports/{report.pk}"
        if to_status == Status.SUBMITTED:
            report.submitted_by, report.submitted_at = user, timezone.now()
            report.review_comment = ""
            notify_permission(REVIEW, f"Report to review: {report.title}", link, exclude=user)
        elif to_status in (Status.APPROVED, Status.REVISION_REQUIRED):
            report.review_comment = comment
            words = "approved" if to_status == Status.APPROVED else "returned for changes"
            notify([report.created_by, report.submitted_by], f"Your report was {words}: {report.title}", link)
        report.save()

    return run


def reviewable(*states):
    # Nobody approves a report they submitted.
    return lambda user, r: r.status in states and (user.is_superuser or r.submitted_by_id != user.pk)


class ReportViewSet(ResourceViewSet):
    model = ActivityReport
    serializer_class = ReportSerializer
    area_lookup = AREA
    branch_lookup = BRANCH
    search_in = ("title",)
    filter_on = ("status", "branch", "electoral_area", "period")
    steps = {
        "submit": Step(
            "Submit for review", CHANGE, move(Status.SUBMITTED),
            when=lambda u, r: r.status in ActivityReport.EDITABLE,
        ),
        "start-review": Step(
            "Start review", REVIEW, move(Status.UNDER_REVIEW), when=reviewable(Status.SUBMITTED)
        ),
        "approve": Step(
            "Approve", REVIEW, move(Status.APPROVED),
            when=reviewable(Status.SUBMITTED, Status.UNDER_REVIEW), comment="optional",
        ),
        "request-revision": Step(
            "Return for changes", REVIEW, move(Status.REVISION_REQUIRED),
            when=reviewable(Status.SUBMITTED, Status.UNDER_REVIEW), comment="required",
        ),
    }  # fmt: skip

    @property
    def extra_permissions(self):
        return {"history": "reports.view_activityreport"}

    def base_queryset(self):
        return ActivityReport.objects.select_related("branch", "electoral_area")

    def check_editable(self, obj):
        if obj.status not in ActivityReport.EDITABLE:
            raise ValidationError({"non_field_errors": ["A submitted report cannot be changed."]})

    @extend_schema(responses=TransitionSerializer(many=True))
    @action(detail=True)
    def history(self, request, pk=None):
        rows = self.get_object().history.select_related("actor")
        return Response(TransitionSerializer(rows, many=True).data)
