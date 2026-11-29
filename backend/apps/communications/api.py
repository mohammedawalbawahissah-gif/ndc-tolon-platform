from django.db.models import Q
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from apps.access.models import RoleGrant
from apps.access.services import _in_force, grants_with, has_constituency_permission
from apps.accounts.models import User
from apps.core.resources import ResourceSerializer, ResourceViewSet, Step
from apps.core.units import AREA, BRANCH, one_unit_rule, within
from apps.notifications.services import notify
from apps.organization.models import Level

from .models import Notice

VIEW = "communications.view_notice"
ADD = "communications.add_notice"
CHANGE = "communications.change_notice"


class NoticeSerializer(ResourceSerializer):
    unit_name = serializers.CharField(read_only=True)
    state = serializers.SerializerMethodField()
    editable = serializers.SerializerMethodField()

    class Meta:
        model = Notice
        fields = ["id", "title", "body", "electoral_area", "branch", "unit_name", "sent_at", "state",
                  "editable", "actions"]  # fmt: skip
        read_only_fields = ["sent_at"]

    def get_state(self, obj) -> str:
        return "Sent" if obj.sent_at else "Draft"

    def get_editable(self, obj) -> bool:
        return obj.sent_at is None

    def validate(self, attrs):
        one_unit_rule(attrs, self.instance)
        return attrs


def audience(notice):
    """Officers a notice is addressed to."""
    grants = RoleGrant.objects.filter(_in_force())
    if notice.branch_id:
        grants = grants.filter(Q(branch=notice.branch_id) | Q(electoral_area=notice.branch.electoral_area_id))
    elif notice.electoral_area_id:
        grants = grants.filter(
            Q(electoral_area=notice.electoral_area_id) | Q(branch__electoral_area=notice.electoral_area_id)
        )
    return User.objects.filter(is_active=True, pk__in=grants.values("user_id"))


def addressed_to(user) -> Q:
    """Sent notices for the whole constituency or for a unit the officer serves."""
    grants = grants_with(user, VIEW)
    areas = grants.filter(level=Level.ELECTORAL_AREA).values("electoral_area_id")
    branches = grants.filter(level=Level.BRANCH).values("branch_id")
    return Q(sent_at__isnull=False) & (
        Q(electoral_area__isnull=True, branch__isnull=True)
        | Q(branch_id__in=branches)
        | Q(branch__electoral_area_id__in=areas)
        | Q(electoral_area_id__in=areas)
        | Q(electoral_area_id__in=grants.filter(level=Level.BRANCH).values("branch__electoral_area_id"))
    )


def _send(view, notice, comment):
    notice.sent_at = timezone.now()
    notice.save(update_fields=["sent_at", "updated_at"])
    notify(
        audience(notice),
        f"Notice: {notice.title}",
        f"/portal/notices/{notice.pk}",
        exclude=view.request.user,
    )


class NoticeViewSet(ResourceViewSet):
    model = Notice
    serializer_class = NoticeSerializer
    area_lookup = AREA
    branch_lookup = BRANCH
    search_in = ("title",)
    steps = {"send": Step("Send to officers", ADD, _send, when=lambda u, n: n.sent_at is None)}

    def records(self):
        user = self.request.user
        queryset = Notice.objects.select_related("branch", "electoral_area")
        perm = self.required_permissions.get(self.action, VIEW)
        if perm != VIEW:
            return within(user, perm, queryset)
        # Writers see drafts in their scope; everyone sees what was sent to them.
        if has_constituency_permission(user, ADD):
            return queryset
        managed = within(user, ADD, Notice.objects.all()).values("pk")
        return queryset.filter(Q(pk__in=managed) | addressed_to(user))

    def may(self, perm, notice):
        if perm == VIEW:
            return True
        return super().may(perm, notice)

    def check_editable(self, notice):
        if notice.sent_at:
            raise ValidationError({"non_field_errors": ["A sent notice cannot be changed."]})
