from django.db import transaction
from rest_framework import mixins, serializers, viewsets
from rest_framework.validators import UniqueValidator

from apps.access.permissions import ScopedPermissions
from apps.access.services import scope_q
from apps.audit.services import record

from .models import Branch, Constituency, ElectoralArea, Position

UNIT_FIELDS = ["id", "name", "code", "slug", "is_active", "latitude", "longitude", "coordinates_verified"]


class UnitValidationMixin:
    def validate(self, attrs):
        def current(name):
            return attrs.get(name, getattr(self.instance, name, None))

        if (current("latitude") is None) != (current("longitude") is None):
            raise serializers.ValidationError({"latitude": "Give both coordinates or neither."})
        if current("coordinates_verified") and current("latitude") is None:
            raise serializers.ValidationError({"coordinates_verified": "There are no coordinates to verify."})

        parent_field = self.parent_field
        parent = current(parent_field)
        name = current("name")
        clash = self.Meta.model.objects.filter(name__iexact=name, **{parent_field: parent})
        if self.instance:
            clash = clash.exclude(pk=self.instance.pk)
        if clash.exists():
            raise serializers.ValidationError({"name": "This name is already in use here."})
        return attrs


class ElectoralAreaSerializer(UnitValidationMixin, serializers.ModelSerializer):
    parent_field = "constituency"
    slug = serializers.SlugField(validators=[UniqueValidator(queryset=ElectoralArea.objects.all())])

    class Meta:
        model = ElectoralArea
        fields = [*UNIT_FIELDS, "constituency"]
        validators = []


class BranchSerializer(UnitValidationMixin, serializers.ModelSerializer):
    parent_field = "electoral_area"
    slug = serializers.SlugField(validators=[UniqueValidator(queryset=Branch.objects.all())])
    electoral_area_name = serializers.CharField(source="electoral_area.name", read_only=True)

    class Meta:
        model = Branch
        fields = [*UNIT_FIELDS, "electoral_area", "electoral_area_name"]
        validators = []


class ConstituencySerializer(serializers.ModelSerializer):
    class Meta:
        model = Constituency
        fields = ["id", "name", "slug"]


class PositionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Position
        fields = ["id", "title", "level", "portfolio", "order", "is_active"]


class AuditedViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    """No delete: organizational records are deactivated instead."""

    permission_classes = [ScopedPermissions]
    http_method_names = ["get", "post", "patch", "head", "options"]

    @transaction.atomic
    def perform_create(self, serializer):
        obj = serializer.save(created_by=self.request.user)
        record(f"{obj._meta.model_name}.created", actor=self.request.user, target=obj, request=self.request)

    @transaction.atomic
    def perform_update(self, serializer):
        changed = sorted(serializer.validated_data)
        obj = serializer.save()
        record(
            f"{obj._meta.model_name}.updated",
            actor=self.request.user,
            target=obj,
            request=self.request,
            fields=changed,
        )


def permissions_for(model: str) -> dict[str, str]:
    return {
        "list": f"organization.view_{model}",
        "retrieve": f"organization.view_{model}",
        "create": f"organization.add_{model}",
        "partial_update": f"organization.change_{model}",
    }


class ConstituencyViewSet(AuditedViewSet):
    queryset = Constituency.objects.all()
    serializer_class = ConstituencySerializer
    required_permissions = permissions_for("constituency")
    constituency_only = True


class PositionViewSet(AuditedViewSet):
    queryset = Position.objects.all()
    serializer_class = PositionSerializer
    required_permissions = permissions_for("position")
    constituency_only = True


class ElectoralAreaViewSet(AuditedViewSet):
    """Reading is limited to the officer's scope. Writing needs constituency scope."""

    serializer_class = ElectoralAreaSerializer
    required_permissions = permissions_for("electoralarea")
    constituency_only_actions = {"create", "partial_update"}

    def get_queryset(self):
        perm = self.required_permissions.get(self.action, "organization.view_electoralarea")
        return ElectoralArea.objects.filter(scope_q(self.request.user, perm, area="pk"))


class BranchViewSet(AuditedViewSet):
    serializer_class = BranchSerializer
    required_permissions = permissions_for("branch")
    constituency_only_actions = {"create", "partial_update"}

    def get_queryset(self):
        perm = self.required_permissions.get(self.action, "organization.view_branch")
        return Branch.objects.select_related("electoral_area").filter(
            scope_q(self.request.user, perm, area="electoral_area_id", branch="pk")
        )
