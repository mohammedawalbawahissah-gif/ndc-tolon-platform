from rest_framework import serializers

from apps.access.services import has_constituency_permission
from apps.accounts.models import User
from apps.core.resources import ResourceSerializer, ResourceViewSet
from apps.notifications.services import notify

from .models import Enquiry


class EnquirySerializer(ResourceSerializer):
    kind_name = serializers.CharField(source="get_kind_display", read_only=True)
    category_name = serializers.CharField(source="get_category_display", read_only=True)
    status_name = serializers.CharField(source="get_status_display", read_only=True)
    assignee = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(is_active=True), allow_null=True, required=False
    )

    class Meta:
        model = Enquiry
        fields = ["id", "kind", "kind_name", "category", "category_name", "name", "phone", "email", "message",
                  "language", "status", "status_name", "assignee", "internal_notes", "created_at",
                  "actions"]  # fmt: skip
        # What the visitor wrote is never edited.
        read_only_fields = ["kind", "category", "name", "phone", "email", "message", "language"]

    def validate_assignee(self, user):
        if user and not has_constituency_permission(user, "contact.view_enquiry"):
            raise serializers.ValidationError("This officer cannot open enquiries.")
        return user


class EnquiryViewSet(ResourceViewSet):
    model = Enquiry
    serializer_class = EnquirySerializer
    http_method_names = ["get", "patch", "head", "options"]
    search_in = ("name", "message", "phone", "email")
    filter_on = ("status", "kind", "category")

    def perform_update(self, serializer):
        before = serializer.instance.assignee_id
        super().perform_update(serializer)
        enquiry = serializer.instance
        if enquiry.assignee_id and enquiry.assignee_id != before:
            notify([enquiry.assignee], "An enquiry was assigned to you", f"/portal/enquiries/{enquiry.pk}")
