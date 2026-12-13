"""Production. Every secret and address comes from the environment; see docs/deployment.md."""

import os

from cryptography.fernet import Fernet
from django.core.exceptions import ImproperlyConfigured

from config import env

from .base import *  # noqa: F403


def _flag(name: str, default: bool) -> bool:
    value = os.environ.get(name, "").strip().lower()
    if not value:
        return default
    if value not in ("true", "false"):
        raise ImproperlyConfigured(f"{name} must be true or false.")
    return value == "true"


DEBUG = False
SECRET_KEY = env.required("DJANGO_SECRET_KEY")
if len(SECRET_KEY) < 50:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be at least 50 characters.")
ALLOWED_HOSTS = env.csv("DJANGO_ALLOWED_HOSTS")
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS must be set in production.")
if not CSRF_TRUSTED_ORIGINS:  # noqa: F405
    # The browser's origin is the website's, not the API's, so sign-in fails without it.
    raise ImproperlyConfigured("DJANGO_CSRF_TRUSTED_ORIGINS must be set to the website address.")

# Serves the admin's stylesheets; Django does not serve static files with DEBUG off.
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")  # noqa: F405

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
# Set DJANGO_SSL_REDIRECT=false only if the website reaches the API over a private network.
SECURE_SSL_REDIRECT = _flag("DJANGO_SSL_REDIRECT", True)
SECURE_REDIRECT_EXEMPT = [r"^api/v1/public/health/$"]  # the host's health check uses plain HTTP
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = int(os.environ.get("DJANGO_HSTS_SECONDS") or 3600)  # raise once HTTPS is stable
SECURE_REFERRER_POLICY = "same-origin"

# Encryption keys. Losing them makes the encrypted membership fields unreadable.
# To change the field key, put the new one first: FIELD_ENCRYPTION_KEY=new,old
FIELD_ENCRYPTION_KEYS = env.csv("FIELD_ENCRYPTION_KEY")
if not FIELD_ENCRYPTION_KEYS:
    raise ImproperlyConfigured("FIELD_ENCRYPTION_KEY must be set in production.")
try:
    for _key in FIELD_ENCRYPTION_KEYS:
        Fernet(_key)
except ValueError as exc:
    raise ImproperlyConfigured("FIELD_ENCRYPTION_KEY is not a valid key.") from exc
BLIND_INDEX_KEY = env.required("BLIND_INDEX_KEY")
if len(BLIND_INDEX_KEY) < 32:
    raise ImproperlyConfigured("BLIND_INDEX_KEY must be at least 32 characters.")

REQUIRE_TWO_FACTOR = _flag("REQUIRE_TWO_FACTOR", True)
MEMBERSHIP_MODE = os.environ.get("MEMBERSHIP_MODE", "off").strip().lower() or "off"
if MEMBERSHIP_MODE not in ("off", "test", "live"):
    raise ImproperlyConfigured("MEMBERSHIP_MODE must be off, test or live.")
if MEMBERSHIP_MODE == "live" and not REQUIRE_TWO_FACTOR:
    raise ImproperlyConfigured("Live membership records require two-step sign-in.")

# Uploaded files must survive a redeploy: Cloudflare R2 (or any S3 service), or a mounted volume.
if os.environ.get("R2_BUCKET"):
    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                "bucket_name": env.required("R2_BUCKET"),
                "endpoint_url": env.required("R2_ENDPOINT_URL"),
                "access_key": env.required("R2_ACCESS_KEY_ID"),
                "secret_key": env.required("R2_SECRET_ACCESS_KEY"),
                "region_name": os.environ.get("R2_REGION") or "auto",
                "signature_version": "s3v4",
                "default_acl": None,  # the bucket stays private; Django serves the files
                "file_overwrite": False,
            },
        },
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
elif not os.environ.get("DJANGO_MEDIA_ROOT"):
    raise ImproperlyConfigured("Set the R2_* variables, or DJANGO_MEDIA_ROOT to a persistent volume.")
