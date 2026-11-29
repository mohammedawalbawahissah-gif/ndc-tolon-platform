from rest_framework import serializers, viewsets

from apps.access.permissions import ScopedPermissions

from .models import AuditEvent


class AuditEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditEvent
        fields = ["id", "created_at", "actor", "action", "target_type", "target_id", "metadata"]


class AuditEventViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = AuditEvent.objects.all()
    serializer_class = AuditEventSerializer
    permission_classes = [ScopedPermissions]
    constituency_only = True
    required_permissions = {"list": "audit.view_auditevent", "retrieve": "audit.view_auditevent"}
