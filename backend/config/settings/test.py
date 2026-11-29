"""Automated tests. Uses PostgreSQL, like production."""

from .base import *  # noqa: F403

DEBUG = False
SECRET_KEY = "test-only-key-never-used-outside-tests"
ALLOWED_HOSTS = ["testserver", "localhost"]
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # speed only
