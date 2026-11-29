"""Local development."""

from config import env

from .base import *  # noqa: F403

DEBUG = True
SECRET_KEY = env.required("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env.csv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
