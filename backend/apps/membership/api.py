import csv

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.http import HttpResponse
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.services import has_constituency_permission
from apps.audit.services import record
from apps.core import crypto
from apps.core.resources import ResourceSerializer, ResourceViewSet, Step
from apps.organization.models import Branch

from . import services
from .models import ConsentRecord, Member, MemberHistory

VIEW = "membership.view_member"
CHANGE = "membership.change_member"
VERIFY = "membership.verify_member"
REMOVE = "membership.delete_member"
EXPORT = "membership.export_member"
Verification = Member.Verification


class MembershipSwitch:
    """Nothing in the register is reachable unless the deployment switches it on."""

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if settings.MEMBERSHIP_MODE == "off":
            raise PermissionDenied("The membership register is switched off.")


def translate_errors(field, work):
    try:
        return work()
    except DjangoValidationError as exc:
        raise serializers.ValidationError(exc.messages) from exc


class MemberRowSerializer(serializers.ModelSerializer):
    """For lists: no birth year or card number, and the phone is masked."""

    name = serializers.CharField(source="full_name", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True)
    phone_masked = serializers.SerializerMethodField()
    verification_name = serializers.CharField(source="get_verification_display", read_only=True)
    activity_name = serializers.CharField(source="get_activity_display", read_only=True)

    class Meta:
        model = Member
        fields = ["id", "reference", "name", "branch_name", "phone_masked", "verification_name",
                  "activity_name"]  # fmt: skip

    def get_phone_masked(self, obj) -> str:
        phone = obj.phone
        return f"•••• {phone[-3:]}" if phone else ""


class MemberSerializer(ResourceSerializer):
    name = serializers.CharField(source="full_name", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True)
    birth_year = serializers.IntegerField()
    phone = serializers.CharField(required=False, allow_blank=True, max_length=30)
    party_card_number = serializers.CharField(required=False, allow_blank=True, max_length=40)
    verification_name = serializers.CharField(source="get_verification_display", read_only=True)
    activity_name = serializers.CharField(source="get_activity_display", read_only=True)
    editable = serializers.SerializerMethodField()
    consent_method = serializers.ChoiceField(ConsentRecord.Method.choices, write_only=True, required=False)
    consent_date = serializers.DateField(write_only=True, required=False)
    notice_version = serializers.CharField(write_only=True, required=False, max_length=30)

    class Meta:
        model = Member
        fields = ["id", "reference", "name", "first_name", "last_name", "other_names", "sex", "birth_year",
                  "phone", "party_card_number", "branch", "branch_name", "date_joined", "verification",
                  "verification_name", "activity", "activity_name", "editable", "consent_method",
                  "consent_date", "notice_version", "actions"]  # fmt: skip
        read_only_fields = ["reference", "verification", "activity"]

    def get_editable(self, obj) -> bool:
        return obj.removed_at is None

    def validate_birth_year(self, value):
        return translate_errors("birth_year", lambda: services.clean_birth_year(value))

    def validate_phone(self, value):
        return translate_errors("phone", lambda: services.clean_phone(value))

    def validate_date_joined(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError("This date is in the future.")
        return value

    def validate(self, attrs):
        if self.instance is None:
            missing = {
                name: "Consent must be recorded before a person is registered."
                for name in ("consent_method", "consent_date", "notice_version")
                if not attrs.get(name)
            }
            if missing:
                raise serializers.ValidationError(missing)
            if attrs["consent_date"] > timezone.localdate():
                raise serializers.ValidationError({"consent_date": "This date is in the future."})
        else:
            for name in ("consent_method", "consent_date", "notice_version"):
                attrs.pop(name, None)

        card = "".join(attrs.get("party_card_number", "").split()).upper()
        others = Member.objects.exclude(pk=getattr(self.instance, "pk", None))
        if card and others.filter(party_card_index=crypto.blind_index(card)).exists():
            raise serializers.ValidationError({"party_card_number": "This card number is already recorded."})
        phone = attrs.get("phone")
        if self.instance is None and phone:
            if others.filter(
                phone_index=crypto.blind_index(phone),
                first_name__iexact=attrs["first_name"],
                last_name__iexact=attrs["last_name"],
            ).exists():
                raise serializers.ValidationError({"phone": "This person appears to be registered already."})
        return attrs

    def _apply(self, member, data):
        for name, setter in (
            ("birth_year", member.set_birth_year),
            ("phone", member.set_phone),
            ("party_card_number", member.set_party_card),
        ):
            if name in data:
                setter(data.pop(name))
        for name, value in data.items():
            setattr(member, name, value)
        member.save()
        return member

    def create(self, data):
        consent = {
            "method": data.pop("consent_method"),
            "given_on": data.pop("consent_date"),
            "notice_version": data.pop("notice_version"),
        }
        actor = data["created_by"]
        member = self._apply(Member(), data)
        services.add_consent(member, actor, **consent)
        services.history(member, actor, "created")
        return member

    def update(self, member, data):
        changed = list(data)
        actor = self.context["request"].user
        # A changed identity has to be verified again.
        identity = {"first_name", "last_name", "other_names", "birth_year", "party_card_number", "branch"}
        before = {name: getattr(member, name) for name in identity}
        member = self._apply(member, data)
        if any(getattr(member, name) != value for name, value in before.items()):
            if member.verification == Verification.VERIFIED:
                member.verification = Verification.PENDING
                member.verified_by = member.verified_at = None
                member.save()
        services.history(member, actor, "updated", changed)
        return member


def _verify(view, member, comment):
    member.verification = Verification.VERIFIED
    member.verified_by, member.verified_at = view.request.user, timezone.now()
    member.save()
    services.history(member, view.request.user, "verified")


def _reject(view, member, comment):
    member.verification = Verification.REJECTED
    member.verified_by = member.verified_at = None
    member.save()
    services.history(member, view.request.user, "rejected", comment=comment)


def _activity(value):
    def run(view, member, comment):
        member.activity = value
        member.save()
        services.history(member, view.request.user, value, comment=comment)

    return run


def _withdraw_consent(view, member, comment):
    member.consents.filter(withdrawn_on__isnull=True).update(withdrawn_on=timezone.localdate())
    member.activity = Member.Activity.INACTIVE
    member.save()
    services.history(member, view.request.user, "consent_withdrawn", comment=comment)


def _remove(view, member, comment):
    services.remove_personal_data(member, view.request.user, comment)


def present(member) -> bool:
    return member.removed_at is None


class HistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = MemberHistory
        fields = ["action", "fields", "comment", "actor_name", "created_at"]

    def get_actor_name(self, row) -> str:
        user = row.actor
        return (user.get_full_name() or user.email or user.phone or "") if user else "System"


class ConsentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConsentRecord
        fields = ["method", "notice_version", "given_on", "withdrawn_on"]


class MemberViewSet(MembershipSwitch, ResourceViewSet):
    model = Member
    serializer_class = MemberSerializer
    area_lookup = "branch__electoral_area_id"
    branch_lookup = "branch_id"
    filter_on = ("branch", "verification", "activity", "sex")
    steps = {
        "verify": Step(
            "Verify", VERIFY, _verify,
            # Whoever entered a record does not verify it.
            when=lambda u, m: present(m) and m.verification != Verification.VERIFIED
            and (u.is_superuser or m.created_by_id != u.pk),
        ),
        "reject": Step(
            "Reject", VERIFY, _reject, comment="required",
            when=lambda u, m: present(m) and m.verification != Verification.REJECTED,
        ),
        "deactivate": Step(
            "Mark inactive", CHANGE, _activity(Member.Activity.INACTIVE), comment="optional",
            when=lambda u, m: present(m) and m.activity == Member.Activity.ACTIVE,
        ),
        "activate": Step(
            "Mark active", CHANGE, _activity(Member.Activity.ACTIVE),
            when=lambda u, m: present(m) and m.activity == Member.Activity.INACTIVE
            and m.consents.filter(withdrawn_on__isnull=True).exists(),
        ),
        "withdraw-consent": Step(
            "Record withdrawal of consent", CHANGE, _withdraw_consent, comment="optional",
            when=lambda u, m: present(m) and m.consents.filter(withdrawn_on__isnull=True).exists(),
        ),
        "remove-data": Step(
            "Remove personal data permanently", REMOVE, _remove, comment="required",
            when=lambda u, m: present(m),
        ),
    }  # fmt: skip

    @property
    def extra_permissions(self):
        return {"history": VIEW, "consents": VIEW}

    def get_serializer_class(self):
        return MemberRowSerializer if self.action == "list" else MemberSerializer

    def base_queryset(self):
        return Member.objects.select_related("branch")

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        term = self.request.query_params.get("search", "").strip()[:100]
        if self.action != "list" or not term:
            return queryset
        # Encrypted values can only be matched exactly.
        match = Q(reference__iexact=term)
        match |= Q(party_card_index=crypto.blind_index("".join(term.split()).upper()))
        try:
            phone = services.clean_phone(term)
        except DjangoValidationError:
            phone = ""
        if phone:
            match |= Q(phone_index=crypto.blind_index(phone))
        names = Q()
        for word in term.split():
            names &= Q(first_name__icontains=word) | Q(last_name__icontains=word)
        return queryset.filter(match | names)

    def retrieve(self, request, *args, **kwargs):
        member = self.get_object()
        self.audit("viewed", member)  # opening a full record is always logged
        response = Response(self.get_serializer(member).data)
        response["Cache-Control"] = "no-store"
        return response

    def check_editable(self, member):
        if not present(member):
            raise ValidationError({"non_field_errors": ["The personal data of this record was removed."]})

    @extend_schema(responses=HistorySerializer(many=True))
    @action(detail=True)
    def history(self, request, pk=None):
        rows = self.get_object().history.select_related("actor")
        return Response(HistorySerializer(rows, many=True).data)

    @extend_schema(responses=ConsentSerializer(many=True))
    @action(detail=True)
    def consents(self, request, pk=None):
        return Response(ConsentSerializer(self.get_object().consents.all(), many=True).data)


class ExportSerializer(serializers.Serializer):
    reason = serializers.CharField(min_length=10, max_length=500)
    branch = serializers.UUIDField(required=False, allow_null=True)


def spreadsheet_safe(value) -> str:
    """Stop a stored value being run as a formula when the file is opened."""
    text = "" if value is None else str(value)
    return f"'{text}" if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


class ExportView(MembershipSwitch, APIView):
    """A separate permission, a written reason and an audit entry for every export."""

    @extend_schema(request=ExportSerializer, responses={(200, "text/csv"): str})
    def post(self, request):
        if not has_constituency_permission(request.user, EXPORT):
            raise PermissionDenied()
        data = ExportSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        members = Member.objects.select_related("branch").filter(removed_at__isnull=True)
        branch = data.validated_data.get("branch")
        if branch:
            if not Branch.objects.filter(pk=branch).exists():
                raise ValidationError({"branch": ["Choose a Branch from the list."]})
            members = members.filter(branch=branch)
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="members-{timezone.localdate()}.csv"'
        response["Cache-Control"] = "no-store"
        response.write("\ufeff")  # byte-order mark, so Excel reads UTF-8
        writer = csv.writer(response)
        writer.writerow(
            ["Reference", "First name", "Other names", "Last name", "Sex", "Year of birth",
             "Phone", "Party card", "Branch", "Date joined", "Verification", "Status"]
        )  # fmt: skip
        count = 0
        for m in members.iterator():
            count += 1
            writer.writerow(
                spreadsheet_safe(v)
                for v in (
                    m.reference,
                    m.first_name,
                    m.other_names,
                    m.last_name,
                    m.get_sex_display(),
                    m.birth_year,
                    m.phone,
                    m.party_card_number,
                    m.branch.name,
                    m.date_joined,
                    m.get_verification_display(),
                    m.get_activity_display(),
                )  # fmt: skip
            )
        record(
            "member.exported",
            actor=request.user,
            request=request,
            count=count,
            branch=str(branch) if branch else None,
            reason=data.validated_data["reason"],
        )
        return response
