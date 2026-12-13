"""The shared shape of portal endpoints.

Every resource gets the same rules: permissions come from the model, records
outside the officer's scope do not exist (404), writes are checked against the
target unit and audited, and workflow steps are offered only to those who may
take them. The server decides; the screens only display what it offers.
"""

from collections.abc import Callable
from dataclasses import dataclass

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.functional import cached_property
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import MethodNotAllowed, NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.access.permissions import ScopedPermissions
from apps.access.services import has_permission_anywhere, may_act_on_unit, scope_q
from apps.audit.services import record

from .models import Language, Translation


@dataclass
class Step:
    """One workflow step on a record."""

    label: str
    perm: str
    run: Callable  # run(view, obj, comment)
    when: Callable = lambda user, obj: True
    comment: str = "none"  # none, optional or required


class ActionInfoSerializer(serializers.Serializer):
    name = serializers.CharField()
    label = serializers.CharField()
    comment = serializers.CharField()


class ActionRequestSerializer(serializers.Serializer):
    comment = serializers.CharField(required=False, allow_blank=True, max_length=1000)


class TranslationSerializer(serializers.Serializer):
    language = serializers.CharField()
    language_name = serializers.CharField()
    status = serializers.CharField(allow_null=True)
    status_name = serializers.CharField()
    review_comment = serializers.CharField(allow_blank=True)
    values = serializers.DictField(child=serializers.CharField(allow_blank=True))
    can_edit = serializers.BooleanField()
    can_submit = serializers.BooleanField()
    can_review = serializers.BooleanField()


class ResourceSerializer(serializers.ModelSerializer):
    actions = serializers.SerializerMethodField()

    def get_actions(self, obj) -> list[dict]:
        view = self.context.get("view")
        # Only single records: working these out for every row of a list is wasteful.
        if view is None or getattr(view, "action", None) == "list":
            return []
        return view.available_steps(obj)


class ResourceViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    model = None
    permission_classes = [ScopedPermissions]
    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]

    # Scoping. Leave both as None for constituency-wide resources.
    area_lookup = None
    branch_lookup = None

    search_in: tuple = ()
    filter_on: tuple = ()
    allow_delete = False
    steps: dict[str, Step] = {}
    extra_permissions: dict[str, str] = {}

    translation_model: type[Translation] | None = None
    translation_fields: tuple = ()
    required_translation_fields: tuple = ()
    approve_perm: str | None = None
    allow_self_approval = False
    # When True, an approver who edits wording that is already approved and live keeps it live.
    approver_edits_stay_live = False

    def perm(self, verb: str) -> str:
        return f"{self.model._meta.app_label}.{verb}_{self.model._meta.model_name}"

    @cached_property
    def required_permissions(self) -> dict[str, str]:
        view, change = self.perm("view"), self.perm("change")
        required = {
            "list": view,
            "retrieve": view,
            "create": self.perm("add"),
            "partial_update": change,
            "update": change,
            "act": view,  # each step then checks its own permission
        }
        if self.allow_delete:
            required["destroy"] = self.perm("delete")
        if self.translation_model:
            required.update(translations=view, save_translation=change, translation_step=view)
        return {**required, **self.extra_permissions}

    @property
    def scoped(self) -> bool:
        return bool(self.area_lookup or self.branch_lookup)

    @property
    def constituency_only(self) -> bool:
        return not self.scoped

    def base_queryset(self):
        return self.model.objects.all()

    def scope_filter(self, perm: str) -> Q:
        if not self.scoped:
            return Q()
        return scope_q(self.request.user, perm, area=self.area_lookup, branch=self.branch_lookup)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return self.model.objects.none()  # schema generation has no signed-in officer
        return self.records()

    def records(self):
        """The records this officer can reach. Resources with extra rules override this."""
        perm = self.required_permissions.get(self.action, self.perm("view"))
        return self.base_queryset().filter(self.scope_filter(perm))

    def filter_queryset(self, queryset):
        if self.action != "list":
            return queryset
        params = self.request.query_params
        term = params.get("search", "").strip()[:100]
        if term and self.search_in:
            match = Q()
            for lookup in self.search_in:
                match |= Q(**{f"{lookup}__icontains": term})
            queryset = queryset.filter(match)
        for name in self.filter_on:
            value = params.get(name)
            if value:
                try:
                    queryset = queryset.filter(**{name: value})
                except (ValueError, DjangoValidationError) as exc:
                    raise ValidationError({name: ["This filter value is not valid."]}) from exc
        return queryset

    def may(self, perm: str, obj) -> bool:
        """Whether `perm` reaches this particular record."""
        if not has_permission_anywhere(self.request.user, perm):
            return False
        if not self.scoped:
            from apps.access.services import has_constituency_permission

            return has_constituency_permission(self.request.user, perm)
        return self.model.objects.filter(self.scope_filter(perm), pk=obj.pk).exists()

    # Writing -----------------------------------------------------------------

    def check_unit(self, serializer, perm: str) -> None:
        """Refuse creating or moving a record into a unit outside the officer's scope."""
        if not self.scoped:
            return
        data = serializer.validated_data
        instance = serializer.instance
        area = data.get("electoral_area", getattr(instance, "electoral_area", None))
        branch = data.get("branch", getattr(instance, "branch", None))
        if not may_act_on_unit(self.request.user, perm, area=area, branch=branch):
            raise PermissionDenied("That unit is outside your area of responsibility.")

    def audit(self, verb: str, obj, **metadata) -> None:
        record(
            f"{obj._meta.model_name}.{verb}",
            actor=self.request.user,
            target=obj,
            request=self.request,
            **metadata,
        )

    @transaction.atomic
    def perform_create(self, serializer):
        self.check_unit(serializer, self.perm("add"))
        obj = serializer.save(created_by=self.request.user)
        self.audit("created", obj)
        self.after_create(obj)

    def after_create(self, obj):
        pass

    def check_editable(self, obj):
        pass

    @transaction.atomic
    def perform_update(self, serializer):
        self.check_editable(serializer.instance)
        self.check_unit(serializer, self.perm("change"))
        changed = sorted(serializer.validated_data)
        obj = serializer.save()
        self.audit("updated", obj, fields=changed)

    def update(self, request, *args, **kwargs):
        if request.method == "PUT":
            raise MethodNotAllowed("PUT")
        return super().update(request, *args, **kwargs)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        if not self.allow_delete:
            raise MethodNotAllowed("DELETE")
        obj = self.get_object()
        self.audit("deleted", obj)
        obj.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    # Workflow steps ------------------------------------------------------------

    def available_steps(self, obj) -> list[dict]:
        user = self.request.user
        return [
            {"name": name, "label": step.label, "comment": step.comment}
            for name, step in self.steps.items()
            if step.when(user, obj) and self.may(step.perm, obj)
        ]

    @extend_schema(request=ActionRequestSerializer)
    @action(detail=True, methods=["post"], url_path=r"actions/(?P<name>[a-z-]+)")
    def act(self, request, pk=None, name=None):
        obj = self.get_object()
        step = self.steps.get(name)
        if step is None:
            raise NotFound()
        if not self.may(step.perm, obj):
            raise PermissionDenied()
        data = ActionRequestSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        comment = data.validated_data.get("comment", "").strip()
        if step.comment == "required" and not comment:
            raise ValidationError({"comment": ["Say what needs to change."]})
        with transaction.atomic():
            obj = self.model.objects.select_for_update().get(pk=obj.pk)
            if not step.when(request.user, obj):
                raise ValidationError({"status": ["This step is no longer available."]})
            step.run(self, obj, comment)
            self.audit(name.replace("-", "_"), obj)
        obj = self.base_queryset().get(pk=obj.pk)
        return Response(self.get_serializer(obj).data)

    # Translations --------------------------------------------------------------

    def _translation_state(self, obj, language: str, existing=None) -> dict:
        user = self.request.user
        translation = existing or self.translation_model.objects.filter(parent=obj, language=language).first()
        current = translation.status if translation else None
        may_change = self.may(self.perm("change"), obj)
        may_review = bool(self.approve_perm) and self.may(self.approve_perm, obj)
        own = translation is not None and translation.edited_by_id == user.pk
        return {
            "language": language,
            "language_name": Language(language).label,
            "status": current,
            "status_name": translation.get_status_display() if translation else "Not written",
            "review_comment": translation.review_comment if translation else "",
            "values": {f: getattr(translation, f, "") for f in self.translation_fields},
            "can_edit": may_change,
            "can_submit": may_change and current == Translation.Status.DRAFT,
            "can_review": may_review
            and current in (Translation.Status.IN_REVIEW, Translation.Status.APPROVED)
            and (
                current != Translation.Status.IN_REVIEW
                or self.allow_self_approval
                or user.is_superuser
                or not own
            ),
        }

    @extend_schema(responses=TranslationSerializer(many=True))
    @action(detail=True, methods=["get"])
    def translations(self, request, pk=None):
        obj = self.get_object()
        return Response([self._translation_state(obj, code) for code in Language.values])

    @action(detail=True, methods=["put"], url_path=r"translations/(?P<language>en|dag)")
    @transaction.atomic
    def save_translation(self, request, pk=None, language=None):
        obj = self.get_object()
        values = {}
        errors = {}
        for field in self.translation_fields:
            value = str(request.data.get(field, "") or "").strip()
            limit = self.translation_model._meta.get_field(field).max_length or 30_000
            if len(value) > limit:
                errors[field] = [f"Use {limit} characters or fewer."]
            if field in self.required_translation_fields and not value:
                errors[field] = ["This is needed."]
            values[field] = value
        if errors:
            raise ValidationError(errors)
        translation, _ = self.translation_model.objects.get_or_create(
            parent=obj, language=language, defaults={"created_by": request.user}
        )
        for field, value in values.items():
            setattr(translation, field, value)
        stays_live = (
            self.approver_edits_stay_live
            and language == Language.ENGLISH
            and translation.status == Translation.Status.APPROVED
            and bool(self.approve_perm)
            and self.may(self.approve_perm, obj)
        )
        translation.edited_by = request.user
        if stays_live:
            # An approver changing live wording is the review: it stays on the website.
            translation.approved_by = request.user
            translation.approved_at = timezone.now()
        else:
            # Changed wording must be reviewed again before the public sees it.
            translation.status = Translation.Status.DRAFT
            translation.approved_by = None
            translation.approved_at = None
        translation.save()
        self.audit("translation_saved", obj, language=language, kept_live=stays_live)
        return Response(self._translation_state(obj, language, translation))

    @extend_schema(request=ActionRequestSerializer, responses=TranslationSerializer)
    @action(
        detail=True,
        methods=["post"],
        url_path=r"translations/(?P<language>en|dag)/(?P<verb>submit|approve|return)",
    )
    @transaction.atomic
    def translation_step(self, request, pk=None, language=None, verb=None):
        obj = self.get_object()
        translation = (
            self.translation_model.objects.select_for_update().filter(parent=obj, language=language).first()
        )
        if translation is None:
            raise NotFound()
        state = self._translation_state(obj, language, translation)
        comment = str(request.data.get("comment", "")).strip()[:500]
        if verb == "submit":
            if not state["can_edit"]:
                raise PermissionDenied()
            if not state["can_submit"]:
                raise ValidationError({"status": ["Only a draft can be sent for review."]})
            translation.status = Translation.Status.IN_REVIEW
            translation.review_comment = ""
            self.on_translation_submitted(obj, translation)
        else:
            if not (self.approve_perm and self.may(self.approve_perm, obj)):
                raise PermissionDenied()
            if verb == "approve":
                if translation.status != Translation.Status.IN_REVIEW:
                    raise ValidationError({"status": ["Only wording waiting for review can be approved."]})
                if not state["can_review"]:
                    raise PermissionDenied("Someone else must approve wording you wrote.")
                translation.status = Translation.Status.APPROVED
                translation.approved_by = request.user
                translation.approved_at = timezone.now()
                translation.review_comment = ""
            else:
                if translation.status == Translation.Status.DRAFT:
                    raise ValidationError({"status": ["This is already a draft."]})
                if not comment:
                    raise ValidationError({"comment": ["Say what needs to change."]})
                translation.status = Translation.Status.DRAFT
                translation.approved_by = None
                translation.approved_at = None
                translation.review_comment = comment
        translation.save()
        self.audit(f"translation_{verb}", obj, language=language)
        return Response(self._translation_state(obj, language, translation))

    def on_translation_submitted(self, obj, translation):
        pass


def pick_translation(translations, language: str):
    """The approved wording in `language`, else English. Returns (translation, available languages)."""
    approved = {t.language: t for t in translations if t.status == Translation.Status.APPROVED}
    chosen = approved.get(language) or approved.get(Language.ENGLISH)
    return chosen, sorted(approved)
