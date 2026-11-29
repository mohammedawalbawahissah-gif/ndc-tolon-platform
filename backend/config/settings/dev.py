"""Local development."""

import os

from apps.core.crypto import derive_key
from config import env

from .base import *  # noqa: F403

DEBUG = True
SECRET_KEY = env.required("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env.csv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
# The Next.js dev server proxies /api, so Django sees the browser's origin as foreign.
CSRF_TRUSTED_ORIGINS = env.csv("DJANGO_CSRF_TRUSTED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")

# Local development only: made-up membership records, keys derived from the secret.
MEMBERSHIP_MODE = os.environ.get("MEMBERSHIP_MODE", "test")
FIELD_ENCRYPTION_KEYS = env.csv("FIELD_ENCRYPTION_KEY") or [derive_key(SECRET_KEY)]
BLIND_INDEX_KEY = os.environ.get("BLIND_INDEX_KEY") or derive_key(f"index:{SECRET_KEY}")
