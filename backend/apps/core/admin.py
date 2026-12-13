"""The Django admin for every table, for super administrators (see accounts/admin_site.py).

The admin skips the portal's approval steps. What is changed here is written to the
audit log. Kept back on purpose: the audit log is read-only, record histories cannot
be edited, secrets are never shown, and the membership register follows
MEMBERSHIP_MODE.
"""

from django import forms
from django.apps import apps
from django.conf import settings
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm
from django.core.exceptions import ValidationError
from django.db import models, transaction
from rest_framework import serializers

from apps.accounts.identifiers import normalize_email, normalize_phone
from apps.accounts.models import LoginFailure, TwoFactor, User, generate_username
from apps.audit.models import AuditEvent
from apps.audit.services import record
from apps.core import crypto
from apps.core.files import check_document, clean_image
from apps.core.models import RateHit
from apps.documents.api import safe_name
from apps.documents.models import DocumentVersion
from apps.leadership.models import LeaderAssignment
from apps.media_library.models import MediaAsset
from apps.membership import services as membership
from apps.membership.models import Member, MemberHistory
from apps.reports.models import ReportTransition

# Filled in from the signed-in officer, never typed.
ACTOR_FIELDS = ("created_by", "edited_by", "uploaded_by", "recorded_by", "author", "actor")


class AuditedAdmin(admin.ModelAdmin):
    list_per_page = 50
    list_select_related = True

    def get_exclude(self, request, obj=None):
        names = {f.name for f in self.model._meta.fields}
        return [*(self.exclude or ()), *(n for n in ACTOR_FIELDS if n in names)]

    def save_model(self, request, obj, form, change):
        names = {f.name for f in obj._meta.fields}
        for name in ACTOR_FIELDS:
            # Keep the original author; record the latest editor.
            if name in names and (name == "edited_by" or getattr(obj, f"{name}_id") is None):
                setattr(obj, name, request.user)
        super().save_model(request, obj, form, change)

    def log_addition(self, request, obj, message):
        record("admin.added", actor=request.user, target=obj, request=request)
        return super().log_addition(request, obj, message)

    def log_change(self, request, obj, message):
        record("admin.changed", actor=request.user, target=obj, request=request, message=str(message)[:500])
        return super().log_change(request, obj, message)

    def log_deletions(self, request, queryset):
        for obj in queryset:
            record("admin.deleted", actor=request.user, target=obj, request=request)
        return super().log_deletions(request, queryset)


class ReadOnlyAdmin(AuditedAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


class AuditEventAdmin(ReadOnlyAdmin):
    def has_delete_permission(self, request, obj=None):
        return False


class TwoFactorAdmin(ReadOnlyAdmin):
    """Deleting an entry resets that officer's two-step sign-in."""

    fields = ("user", "confirmed_at")


class OfficerChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User

    def clean_email(self):
        return normalize_email(self.cleaned_data.get("email"))

    def clean_phone(self):
        return normalize_phone(self.cleaned_data.get("phone"))


class OfficerAddForm(AdminUserCreationForm):
    class Meta:
        model = User
        fields = ("username", "email", "phone", "first_name", "last_name")

    clean_email = OfficerChangeForm.clean_email
    clean_phone = OfficerChangeForm.clean_phone

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].required = False
        self.fields["username"].help_text = "Leave empty. Officers sign in with email or phone."

    def clean_username(self):
        return self.cleaned_data.get("username") or generate_username()


class OfficerAdmin(AuditedAdmin, UserAdmin):
    form = OfficerChangeForm
    add_form = OfficerAddForm
    list_display = ("first_name", "last_name", "email", "phone", "is_active", "is_superuser")
    search_fields = ("first_name", "last_name", "email", "phone")
    ordering = ("first_name", "last_name")
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("Officer", {"fields": ("first_name", "last_name", "email", "phone")}),
        ("Sign-in", {"fields": ("must_change_password", "temporary_password_expires_at")}),
        ("Access", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"fields": ("email", "phone", "first_name", "last_name", "username")}),
        ("Password", {"fields": ("usable_password", "password1", "password2")}),
    )

    def get_exclude(self, request, obj=None):
        return None


def _checked(function, value):
    """Run a portal upload check and report its message on the admin form."""
    try:
        return function(value)
    except serializers.ValidationError as exc:
        raise ValidationError(exc.detail) from exc


class MediaAssetForm(forms.ModelForm):
    def clean_file(self):
        upload = self.cleaned_data.get("file")
        if upload and "file" in self.changed_data:
            # Same treatment as the portal: re-encoded, so camera and location data go.
            content, self.instance.width, self.instance.height = _checked(clean_image, upload)
            return content
        return upload


class MediaAssetAdmin(AuditedAdmin):
    form = MediaAssetForm
    readonly_fields = ("width", "height")

    def save_model(self, request, obj, form, change):
        old = MediaAsset.objects.filter(pk=obj.pk).values_list("file", flat=True).first() if change else None
        super().save_model(request, obj, form, change)
        if old and old != obj.file.name:
            transaction.on_commit(lambda: obj.file.storage.delete(old))

    def delete_model(self, request, obj):
        self.delete_queryset(request, MediaAsset.objects.filter(pk=obj.pk))

    def delete_queryset(self, request, queryset):
        files = [(a.file.storage, a.file.name) for a in queryset if a.file]
        queryset.delete()
        transaction.on_commit(lambda: [storage.delete(name) for storage, name in files])


class DocumentVersionForm(forms.ModelForm):
    class Meta:
        model = DocumentVersion
        fields = ("document", "file")

    def clean_file(self):
        upload = self.cleaned_data.get("file")
        _checked(check_document, upload)
        return upload


class DocumentVersionAdmin(AuditedAdmin):
    """Earlier versions are kept: add a new one instead of editing."""

    form = DocumentVersionForm

    def has_change_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        upload = form.cleaned_data["file"]
        latest = DocumentVersion.objects.filter(document=obj.document).order_by("-number").first()
        obj.number = latest.number + 1 if latest else 1
        obj.original_name, obj.size = safe_name(upload.name), upload.size
        super().save_model(request, obj, form, change)


class MemberForm(forms.ModelForm):
    birth_year = forms.IntegerField()
    phone = forms.CharField(required=False, max_length=30)
    party_card_number = forms.CharField(required=False, max_length=40)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.birth_year_enc:
            for name in ("birth_year", "phone", "party_card_number"):
                self.initial[name] = getattr(self.instance, name)

    def clean_birth_year(self):
        return membership.clean_birth_year(self.cleaned_data["birth_year"])

    def clean_phone(self):
        return membership.clean_phone(self.cleaned_data.get("phone", ""))

    def clean_party_card_number(self):
        card = "".join(self.cleaned_data.get("party_card_number", "").split()).upper()
        others = Member.objects.exclude(pk=self.instance.pk)
        if card and others.filter(party_card_index=crypto.blind_index(card)).exists():
            raise ValidationError("This card number is already recorded.")
        return card


class MemberAdmin(AuditedAdmin):
    """Read and delete only while membership is switched off. Record consent separately."""

    form = MemberForm
    list_display = ("reference", "first_name", "last_name", "branch", "verification", "activity")
    search_fields = ("reference", "first_name", "last_name")
    list_filter = ("verification", "activity")
    exclude = ("birth_year_enc", "phone_enc", "phone_index", "party_card_enc", "party_card_index")
    autocomplete_fields = ("branch",)

    def has_add_permission(self, request):
        return settings.MEMBERSHIP_MODE != "off" and super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        return settings.MEMBERSHIP_MODE != "off" and super().has_change_permission(request, obj)

    def save_model(self, request, obj, form, change):
        obj.set_birth_year(form.cleaned_data["birth_year"])
        obj.set_phone(form.cleaned_data["phone"])
        obj.set_party_card(form.cleaned_data["party_card_number"])
        if not form.cleaned_data["party_card_number"]:
            obj.party_card_enc = obj.party_card_index = ""
        super().save_model(request, obj, form, change)
        membership.history(obj, request.user, "updated" if change else "created", form.changed_data)

    def get_form(self, request, obj=None, change=False, **kwargs):
        # birth_year, phone and party_card_number are not model fields.
        kwargs["fields"] = [
            "branch", "first_name", "last_name", "other_names", "sex", "date_joined",
            "verification", "activity", "verified_by", "verified_at", "removed_at",
        ]  # fmt: skip
        return super().get_form(request, obj, change, **kwargs)

    def get_fields(self, request, obj=None):
        return [
            "branch", "first_name", "last_name", "other_names", "sex", "birth_year", "phone",
            "party_card_number", "date_joined", "verification", "activity", "verified_by",
            "verified_at", "removed_at",
        ]  # fmt: skip


class LeaderAssignmentForm(forms.ModelForm):
    def clean(self):
        data = super().clean()
        if position := data.get("position"):
            unit = LeaderAssignment(
                position=position,
                electoral_area=data.get("electoral_area"),
                branch=data.get("branch"),
            )
            unit.clean_unit()
        return data


class LeaderAssignmentAdmin(AuditedAdmin):
    form = LeaderAssignmentForm


SPECIAL = {
    LeaderAssignment: LeaderAssignmentAdmin,
    User: OfficerAdmin,
    AuditEvent: AuditEventAdmin,
    TwoFactor: TwoFactorAdmin,
    LoginFailure: ReadOnlyAdmin,  # delete an entry to lift a lockout early
    RateHit: ReadOnlyAdmin,
    MemberHistory: ReadOnlyAdmin,
    ReportTransition: ReadOnlyAdmin,
    MediaAsset: MediaAssetAdmin,
    DocumentVersion: DocumentVersionAdmin,
    Member: MemberAdmin,
}

SEARCHABLE = ("title", "name", "full_name", "first_name", "last_name", "code", "email", "action", "key")


def _options(model) -> dict:
    """Columns, search, filters and lookups worked out from the model's fields."""
    fields = {f.name: f for f in model._meta.fields}
    columns = [
        n
        for n in (
            "parent",
            "leader",
            "position",
            "user",
            "role",
            "language",
            "level",
            "status",
            "is_active",
            "is_public",
            "created_at",
        )  # fmt: skip
        if n in fields
    ]
    search = [n for n in SEARCHABLE if isinstance(fields.get(n), models.CharField)]
    filters = [
        n for n, f in fields.items() if n != "key" and (f.choices or isinstance(f, models.BooleanField))
    ]
    options = {
        "list_display": ("__str__", *columns),
        "search_fields": tuple(search) or ("pk",),
        "list_filter": tuple(filters),
    }
    source = next((n for n in ("title", "name") if n in fields), None)
    if "slug" in fields and source:
        options["prepopulated_fields"] = {"slug": (source,)}
    return options


def register_all() -> None:
    local = [m for c in apps.get_app_configs() if c.name.startswith("apps.") for m in c.get_models()]
    for model in local:
        base = SPECIAL.get(model, AuditedAdmin)
        options = {} if model in (User, Member) else _options(model)
        admin.site.register(model, type(f"{model.__name__}Admin", (base,), options))
    # Large tables are picked by typing, not from a drop-down.
    for model in local:
        model_admin = admin.site._registry[model]
        if model in (TwoFactor, Member):
            continue
        model_admin.autocomplete_fields = tuple(
            f.name
            for f in model._meta.fields
            if f.is_relation and f.related_model in local and f.name not in ACTOR_FIELDS
        )


register_all()
