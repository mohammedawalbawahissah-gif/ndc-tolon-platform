"""Automated tests. Uses PostgreSQL, like production."""

from apps.core.crypto import derive_key

from .base import *  # noqa: F403

DEBUG = False
SECRET_KEY = "test-only-key-never-used-outside-tests"
ALLOWED_HOSTS = ["testserver", "localhost"]
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # speed only
MEMBERSHIP_MODE = "test"
REQUIRE_TWO_FACTOR = False  # tests that need it switch it on
FIELD_ENCRYPTION_KEYS = [derive_key(SECRET_KEY)]
BLIND_INDEX_KEY = derive_key("test-index")
