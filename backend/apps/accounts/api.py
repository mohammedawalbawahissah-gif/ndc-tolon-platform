from django.conf import settings
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.debug import sensitive_post_parameters
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_field
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, Throttled
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.permissions import ScopedPermissions
from apps.access.services import _in_force, all_permissions, constituency_permissions
from apps.audit.services import record

from . import services, throttle, two_factor
from .identifiers import normalize_email, normalize_phone
from .models import User


class LoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(max_length=254, help_text="Email address or phone number")
    password = serializers.CharField(max_length=128, trim_whitespace=False)
    code = serializers.CharField(
        max_length=20, required=False, allow_blank=True, help_text="Two-step sign-in code, if set up"
    )


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(max_length=128, trim_whitespace=False)
    new_password = serializers.CharField(max_length=128, trim_whitespace=False)


class MyRoleSerializer(serializers.Serializer):
    code = serializers.CharField()
    name = serializers.CharField()
    level = serializers.CharField()
    unit = serializers.CharField(allow_null=True)


class MeSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()
    any_permissions = serializers.SerializerMethodField()
    must_set_up_two_factor = serializers.SerializerMethodField()
    membership_mode = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "first_name", "last_name", "email", "phone", "is_superuser",
                  "must_change_password", "roles", "permissions", "any_permissions",
                  "must_set_up_two_factor", "membership_mode"]  # fmt: skip

    def get_must_set_up_two_factor(self, user) -> bool:
        return two_factor.must_enrol(user)

    def get_membership_mode(self, user) -> str:
        return settings.MEMBERSHIP_MODE

    def get_permissions(self, user) -> list[str]:
        return constituency_permissions(user)

    def get_any_permissions(self, user) -> list[str]:
        """Held in any scope. For menus; each endpoint still checks scope."""
        return all_permissions(user)

    @extend_schema_field(MyRoleSerializer(many=True))
    def get_roles(self, user):
        grants = user.role_grants.filter(_in_force()).select_related("role", "electoral_area", "branch")
        return [
            {
                "code": grant.role.code,
                "name": grant.role.name,
                "level": grant.level,
                "unit": getattr(grant.branch or grant.electoral_area, "name", None),
            }
            for grant in grants
        ]


@method_decorator([never_cache, ensure_csrf_cookie], name="dispatch")
class CsrfView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(responses={204: None})
    def get(self, request):
        return Response(status=status.HTTP_204_NO_CONTENT)


@method_decorator([never_cache, csrf_protect, sensitive_post_parameters("password", "code")], name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(request=LoginSerializer, responses=MeSerializer)
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        identifier = serializer.validated_data["identifier"]
        key = throttle.key_for(identifier)

        with transaction.atomic():
            throttle.lock(key)
            if throttle.is_locked(key):
                return error("locked", "Too many attempts. Try again in 15 minutes.", 429)
            user = authenticate(
                request._request, username=identifier, password=serializer.validated_data["password"]
            )
            if user is None:
                throttle.add_failure(key)
                record("auth.login_failed", request=request)
                # One message for every cause, so accounts cannot be discovered.
                return error("invalid_credentials", "Those sign-in details are not correct.", 400)
            if two_factor.enabled(user):
                code = serializer.validated_data.get("code", "")
                if not code:
                    return error("two_factor_required", "Enter the code from your authenticator app.", 400)
                if not two_factor.verify(user, code):
                    throttle.add_failure(key)
                    record("auth.two_factor_failed", target=user, request=request)
                    return error("invalid_code", "That code is not correct.", 400)
            throttle.clear(key)

        login(request._request, user)
        record("auth.login", actor=user, target=user, request=request, superuser=user.is_superuser)
        return Response(MeSerializer(user).data)


def error(code: str, message: str, status_code: int) -> Response:
    return Response({"code": code, "message": message, "fields": {}}, status=status_code)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        record("auth.logout", actor=request.user, request=request)
        logout(request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)


@method_decorator(never_cache, name="dispatch")
class MeView(APIView):
    permission_classes = [IsAuthenticated]  # allowed with a temporary password

    @extend_schema(responses=MeSerializer)
    def get(self, request):
        return Response(MeSerializer(request.user).data)


@method_decorator(sensitive_post_parameters(), name="dispatch")
class PasswordChangeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=PasswordChangeSerializer, responses={204: None})
    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = request.user
        key = throttle.key_for(f"change:{user.pk}")

        with transaction.atomic():
            throttle.lock(key)
            if throttle.is_locked(key):
                return error("locked", "Too many attempts. Try again in 15 minutes.", 429)
            if not user.check_password(data["current_password"]):
                throttle.add_failure(key)
                return Response(
                    {"code": "invalid", "message": "Please correct the errors below.",
                     "fields": {"current_password": ["The current password is not correct."]}},
                    status=400,
                )  # fmt: skip
            throttle.clear(key)

        if data["new_password"] == data["current_password"]:
            raise serializers.ValidationError({"new_password": ["Choose a different password."]})
        try:
            validate_password(data["new_password"], user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": exc.messages}) from exc

        user.set_password(data["new_password"])
        user.must_change_password = False
        user.temporary_password_expires_at = None
        user.save()
        update_session_auth_hash(request._request, user)  # keep this session, end the others
        record("auth.password_changed", actor=user, target=user, request=request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class TwoFactorStateSerializer(serializers.Serializer):
    enabled = serializers.BooleanField()
    required = serializers.BooleanField()
    recovery_codes_left = serializers.IntegerField()


class PasswordSerializer(serializers.Serializer):
    password = serializers.CharField(max_length=128, trim_whitespace=False)


class CodeSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=20)


class TwoFactorSetupSerializer(serializers.Serializer):
    secret = serializers.CharField()
    qr_svg = serializers.CharField()


class RecoveryCodesSerializer(serializers.Serializer):
    recovery_codes = serializers.ListField(child=serializers.CharField())


def field_error(field: str, message: str) -> Response:
    return Response(
        {"code": "invalid", "message": "Please correct the errors below.", "fields": {field: [message]}},
        status=400,
    )


class TwoFactorView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=TwoFactorStateSerializer)
    def get(self, request):
        device = getattr(request.user, "two_factor", None)
        return Response(
            {
                "enabled": two_factor.enabled(request.user),
                "required": two_factor.required(request.user),
                "recovery_codes_left": len(device.recovery_codes) if device else 0,
            }
        )


class _TwoFactorChange(APIView):
    permission_classes = [IsAuthenticated]

    def ready(self, request):
        if request.user.must_change_password:
            raise PermissionDenied("Change your temporary password first.")

    def password_ok(self, request, password: str) -> bool:
        key = throttle.key_for(f"2fa:{request.user.pk}")
        with transaction.atomic():
            throttle.lock(key)
            if throttle.is_locked(key):
                raise Throttled(detail="Too many attempts. Try again in 15 minutes.")
            if request.user.check_password(password):
                throttle.clear(key)
                return True
            throttle.add_failure(key)
        return False


@method_decorator([never_cache, sensitive_post_parameters()], name="dispatch")
class TwoFactorSetupView(_TwoFactorChange):
    @extend_schema(request=PasswordSerializer, responses=TwoFactorSetupSerializer)
    def post(self, request):
        self.ready(request)
        data = PasswordSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        if two_factor.enabled(request.user):
            return error("already_set_up", "Two-step sign-in is already set up.", 400)
        if not self.password_ok(request, data.validated_data["password"]):
            return field_error("password", "The password is not correct.")
        return Response(two_factor.start(request.user))


@method_decorator([never_cache, sensitive_post_parameters()], name="dispatch")
class TwoFactorConfirmView(_TwoFactorChange):
    @extend_schema(request=CodeSerializer, responses=RecoveryCodesSerializer)
    def post(self, request):
        self.ready(request)
        data = CodeSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        codes = two_factor.confirm(request.user, data.validated_data["code"])
        if codes is None:
            return field_error("code", "That code is not correct. Check the time on your phone.")
        record("auth.two_factor_enabled", actor=request.user, target=request.user, request=request)
        return Response({"recovery_codes": codes})


class TwoFactorDisableSerializer(PasswordSerializer):
    code = serializers.CharField(max_length=20)


@method_decorator([never_cache, sensitive_post_parameters()], name="dispatch")
class TwoFactorDisableView(_TwoFactorChange):
    @extend_schema(request=TwoFactorDisableSerializer, responses={204: None})
    def post(self, request):
        self.ready(request)
        data = TwoFactorDisableSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        if two_factor.required(request.user):
            return error("required", "Your role requires two-step sign-in.", 400)
        if not self.password_ok(request, data.validated_data["password"]):
            return field_error("password", "The password is not correct.")
        key = throttle.key_for(f"2fa-code:{request.user.pk}")
        with transaction.atomic():
            throttle.lock(key)
            if throttle.is_locked(key):
                raise Throttled(detail="Too many attempts. Try again in 15 minutes.")
            if not two_factor.verify(request.user, data.validated_data["code"]):
                throttle.add_failure(key)
                return field_error("code", "That code is not correct.")
            throttle.clear(key)
        two_factor.remove(request.user)
        record("auth.two_factor_disabled", actor=request.user, target=request.user, request=request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class OfficerSerializer(serializers.ModelSerializer):
    email = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    phone = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    can_manage = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "first_name", "last_name", "email", "phone", "is_active",
                  "must_change_password", "last_login", "can_manage"]  # fmt: skip
        read_only_fields = ["is_active", "must_change_password", "last_login"]
        extra_kwargs = {"first_name": {"required": True}, "last_name": {"required": True}}

    def get_can_manage(self, user) -> bool:
        request = self.context.get("request")
        return bool(request) and services.may_manage(request.user, user)

    def _clean(self, field, normalize, value):
        try:
            value = normalize(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        others = User.objects.exclude(pk=getattr(self.instance, "pk", None))
        if value and others.filter(**{field: value}).exists():
            raise serializers.ValidationError("Another account already uses this.")
        return value

    def validate_email(self, value):
        return self._clean("email", normalize_email, value)

    def validate_phone(self, value):
        return self._clean("phone", normalize_phone, value)

    def validate(self, attrs):
        if self.instance is None and not (attrs.get("email") or attrs.get("phone")):
            raise serializers.ValidationError({"email": "Give an email address or a phone number."})
        return attrs


class TemporaryPasswordSerializer(serializers.Serializer):
    user = OfficerSerializer()
    temporary_password = serializers.CharField(help_text="Shown once. Give it to the officer privately.")


class OfficerViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = User.objects.order_by("first_name", "last_name", "date_joined")
    serializer_class = OfficerSerializer
    permission_classes = [ScopedPermissions]
    constituency_only = True
    required_permissions = {
        "list": "accounts.view_user",
        "retrieve": "accounts.view_user",
        "create": "accounts.add_user",
        "partial_update": "accounts.change_user",
        "reset_password": "accounts.change_user",
        "activate": "accounts.change_user",
        "deactivate": "accounts.change_user",
        "reset_two_factor": "accounts.change_user",
    }

    def filter_queryset(self, queryset):
        term = self.request.query_params.get("search", "").strip()[:100]
        if self.action != "list" or not term:
            return queryset
        match = Q(first_name__icontains=term) | Q(last_name__icontains=term) | Q(email__icontains=term)
        try:
            phone = normalize_phone(term)
        except DjangoValidationError:
            phone = None
        match |= Q(phone=phone) if phone else Q(phone__icontains=term)
        return queryset.filter(match)

    @extend_schema(parameters=[OpenApiParameter("search", str)])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def _with_password(self, user, password, status_code=200):
        body = {"user": self.get_serializer(user).data, "temporary_password": password}
        response = Response(body, status=status_code)
        response["Cache-Control"] = "no-store"
        return response

    @extend_schema(responses={201: TemporaryPasswordSerializer})
    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, password = services.create_officer(
            actor=request.user, request=request, **serializer.validated_data
        )
        return self._with_password(user, password, status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        user = self.get_object()
        serializer = self.get_serializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = services.update_officer(
            actor=request.user, user=user, request=request, **serializer.validated_data
        )
        return Response(self.get_serializer(user).data)

    @extend_schema(request=None, responses=TemporaryPasswordSerializer)
    @action(detail=True, methods=["post"], url_path="reset-password")
    def reset_password(self, request, pk=None):
        user = self.get_object()
        password = services.reset_password(actor=request.user, user=user, request=request)
        return self._with_password(user, password)

    @extend_schema(request=None, responses={204: None})
    @action(detail=True, methods=["post"], url_path="reset-two-factor")
    def reset_two_factor(self, request, pk=None):
        """For a lost phone. The same guard as password reset applies."""
        user = self.get_object()
        services.ensure_may_manage(request.user, user)
        two_factor.remove(user)
        record("auth.two_factor_reset", actor=request.user, target=user, request=request)
        return Response(status=status.HTTP_204_NO_CONTENT)

    def _set_active(self, request, active):
        user = services.set_active(actor=request.user, user=self.get_object(), active=active, request=request)
        return Response(self.get_serializer(user).data)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        return self._set_active(request, True)

    @extend_schema(request=None)
    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        return self._set_active(request, False)
