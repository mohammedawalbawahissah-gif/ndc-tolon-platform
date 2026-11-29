from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.organization.models import Branch, ElectoralArea

from . import services
from .models import Role, RoleGrant
from .permissions import ScopedPermissions


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ["id", "code", "name", "level", "is_sensitive"]


class RoleGrantSerializer(serializers.ModelSerializer):
    role = serializers.SlugRelatedField(slug_field="code", queryset=Role.objects.all())
    user = serializers.PrimaryKeyRelatedField(queryset=get_user_model().objects.all())
    electoral_area = serializers.PrimaryKeyRelatedField(
        queryset=ElectoralArea.objects.filter(is_active=True), required=False, allow_null=True
    )
    branch = serializers.PrimaryKeyRelatedField(
        queryset=Branch.objects.filter(is_active=True), required=False, allow_null=True
    )

    class Meta:
        model = RoleGrant
        fields = [
            "id", "user", "role", "level", "electoral_area", "branch", "status",
            "starts_at", "ends_at", "created_by", "decided_by", "decided_at",
        ]  # fmt: skip
        read_only_fields = ["level", "status", "starts_at", "created_by", "decided_by", "decided_at"]


class RoleViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [ScopedPermissions]
    constituency_only = True
    required_permissions = {"list": "access.view_rolegrant"}


class RoleGrantViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = RoleGrant.objects.select_related("role")
    serializer_class = RoleGrantSerializer
    permission_classes = [ScopedPermissions]
    constituency_only = True
    required_permissions = {
        "list": "access.view_rolegrant",
        "retrieve": "access.view_rolegrant",
        "create": "access.add_rolegrant",
        "approve": "access.approve_sensitive_grant",
        "reject": "access.approve_sensitive_grant",
        "revoke": "access.revoke_rolegrant",
    }

    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        grant = services.request_grant(actor=request.user, request=request, **serializer.validated_data)
        return Response(self.get_serializer(grant).data, status=status.HTTP_201_CREATED)

    def _respond(self, grant):
        return Response(self.get_serializer(grant).data)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._respond(
            services.decide_grant(actor=request.user, grant=self.get_object(), approve=True, request=request)
        )

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self._respond(
            services.decide_grant(actor=request.user, grant=self.get_object(), approve=False, request=request)
        )

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def revoke(self, request, pk=None):
        return self._respond(
            services.revoke_grant(actor=request.user, grant=self.get_object(), request=request)
        )
