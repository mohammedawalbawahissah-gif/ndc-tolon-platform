"""Django admin with the portal's sign-in rules: super administrators only, the same
lockout, and the two-step code. The admin still bypasses the portal's approval checks."""

from django.conf import settings
from django.contrib import admin
from django.contrib.admin.forms import AdminAuthenticationForm
from django.core.exceptions import ValidationError
from django.db import transaction
from django.forms import CharField, TextInput

from apps.audit.services import record

from . import throttle, two_factor


def _may_use_admin(user) -> bool:
    if not (user.is_active and user.is_staff and user.is_superuser) or user.must_change_password:
        return False
    return not settings.REQUIRE_TWO_FACTOR or two_factor.enabled(user)


class AdminLoginForm(AdminAuthenticationForm):
    code = CharField(
        label="Two-step code",
        max_length=20,
        required=False,
        widget=TextInput(attrs={"autocomplete": "one-time-code"}),
    )

    def clean(self):
        key = throttle.key_for(self.cleaned_data.get("username") or "")
        failure = None
        # Raise only after the transaction, so that a recorded failure is not rolled back.
        with transaction.atomic():
            throttle.lock(key)
            if throttle.is_locked(key):
                failure = ValidationError("Too many attempts. Try again in 15 minutes.")
            else:
                try:
                    super().clean()
                    user = self.get_user()
                    if user is None:  # a field was left empty
                        return self.cleaned_data
                    code = self.cleaned_data.get("code", "")
                    if two_factor.enabled(user) and not two_factor.verify(user, code):
                        raise ValidationError("Enter a current code from your authenticator app.")
                except ValidationError as exc:
                    throttle.add_failure(key)
                    record("auth.admin_login_failed", request=self.request)
                    failure = exc
                else:
                    throttle.clear(key)
        if failure:
            raise failure
        record("auth.admin_login", actor=user, target=user, request=self.request)
        return self.cleaned_data

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not _may_use_admin(user):
            raise ValidationError("This account cannot use the admin. Check it in the officer portal.")


class SecureAdminSite(admin.AdminSite):
    login_form = AdminLoginForm
    login_template = "admin/login_with_code.html"

    def has_permission(self, request):
        return _may_use_admin(request.user)
