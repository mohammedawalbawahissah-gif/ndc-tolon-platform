from rest_framework import serializers, viewsets

from apps.access.permissions import ScopedPermissions

from .models import AuditEvent


class AuditEventSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()

    def get_actor_name(self, event) -> str:
        user = event.actor
        return (user.get_full_name() or user.email or user.phone or "") if user else ""

    class Meta:
        model = AuditEvent
        fields = ["id", "created_at", "actor", "actor_name", "action", "target_type", "target_id", "metadata"]


class AuditEventViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditEvent.objects.select_related("actor")
    serializer_class = AuditEventSerializer
    permission_classes = [ScopedPermissions]
    constituency_only = True
    required_permissions = {"list": "audit.view_auditevent", "retrieve": "audit.view_auditevent"}
