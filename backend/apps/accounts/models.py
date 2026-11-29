import uuid

from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower

from .identifiers import normalize_email, normalize_phone


def generate_username() -> str:
    return uuid.uuid4().hex


class OfficerManager(UserManager):
    def create_user(self, username=None, email=None, password=None, **extra):
        return super().create_user(username or generate_username(), email, password, **extra)

    def create_superuser(self, username=None, email=None, password=None, **extra):
        return super().create_superuser(username or generate_username(), email, password, **extra)


class User(AbstractUser):
    """Officer account. Members of the constituency never log in.

    Officers sign in with their email address or phone number. `username` is an
    internal handle that nobody types.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField("email address", null=True, blank=True, unique=True)
    phone = models.CharField(max_length=16, null=True, blank=True, unique=True)
    must_change_password = models.BooleanField(default=False)
    temporary_password_expires_at = models.DateTimeField(null=True, blank=True)

    objects = OfficerManager()

    class Meta(AbstractUser.Meta):
        constraints = [
            models.UniqueConstraint(Lower("username"), name="accounts_user_username_ci_unique"),
            models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_unique"),
            models.CheckConstraint(
                condition=Q(email__isnull=False) | Q(phone__isnull=False),
                name="accounts_user_has_email_or_phone",
            ),
        ]

    def clean(self):
        # AbstractUser.clean() would turn a missing email into "".
        self.username = self.normalize_username(self.username)

    def save(self, *args, **kwargs):
        self.email = normalize_email(self.email)
        self.phone = normalize_phone(self.phone)
        super().save(*args, **kwargs)


class LoginFailure(models.Model):
    """Short-lived record of a failed sign-in. Holds a keyed hash, not the identifier."""

    key = models.CharField(max_length=64, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)


class TwoFactor(models.Model):
    """An authenticator-app secret. Recovery codes are stored only as hashes."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="two_factor")
    secret_enc = models.TextField()
    confirmed_at = models.DateTimeField(null=True, blank=True)
    last_step = models.BigIntegerField(default=0)  # a code cannot be used twice
    recovery_codes = models.JSONField(default=list, blank=True)
