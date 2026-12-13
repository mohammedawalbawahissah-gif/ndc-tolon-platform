"""Settings shared by every environment."""

import os

import dj_database_url

from config import env

BASE_DIR = env.BACKEND_DIR

INSTALLED_APPS = [
    "config.admin_app.SecureAdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "apps.core",
    "apps.accounts",
    "apps.organization",
    "apps.access",
    "apps.audit",
    "apps.media_library",
    "apps.leadership",
    "apps.publications",
    "apps.events",
    "apps.contact",
    "apps.notifications",
    "apps.website",
    "apps.reports",
    "apps.documents",
    "apps.meetings",
    "apps.tasks",
    "apps.communications",
    "apps.membership",
    "apps.analytics",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "apps.core.middleware.RequestSizeLimitMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    }
]

# PostgreSQL only: tests and development must behave like production.
DATABASES = {"default": dj_database_url.parse(env.required("DATABASE_URL"), conn_max_age=60)}

AUTH_USER_MODEL = "accounts.User"
AUTHENTICATION_BACKENDS = ["apps.accounts.backends.EmailOrPhoneBackend"]

# Signed out after 60 minutes without activity.
SESSION_COOKIE_AGE = 60 * 60
SESSION_SAVE_EVERY_REQUEST = True
# The 60-minute limit is enforced on the server. The cookie ends with the browser, so
# server-rendered page loads count as activity too.
SESSION_EXPIRE_AT_BROWSER_CLOSE = True

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en"
TIME_ZONE = "Africa/Accra"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_TRUSTED_ORIGINS = env.csv("DJANGO_CSRF_TRUSTED_ORIGINS")

# Closed by default: an endpoint must opt in to anonymous access.
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["apps.access.permissions.IsReadyOfficer"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.DefaultPagination",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "apps.core.errors.exception_handler",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "NDC Tolon Digital Platform API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SCHEMA_PATH_PREFIX": r"/api/v1",  # fixed, so every environment generates the same file
    "ENUM_NAME_OVERRIDES": {
        "LanguageEnum": "apps.core.models.Language.choices",
        "ConsentMethodEnum": "apps.membership.models.CONSENT_METHODS",
    },
}

# Uploaded files are private. They are served only by views that check access.
MEDIA_ROOT = os.environ.get("DJANGO_MEDIA_ROOT") or BASE_DIR / "media_private"
DATA_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
MAX_REQUEST_BYTES = 11 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024

# How many reverse proxies in front of Django add to X-Forwarded-For.
TRUSTED_PROXY_COUNT = int(os.environ.get("TRUSTED_PROXY_COUNT") or 0)

# Membership register: "off", "test" (made-up records only) or "live".
MEMBERSHIP_MODE = os.environ.get("MEMBERSHIP_MODE", "off")
MEMBERSHIP_MINIMUM_AGE = int(os.environ.get("MEMBERSHIP_MINIMUM_AGE") or 18)

# Retention periods in months. Zero means none has been approved: nothing is removed.
RETENTION_MEMBERS_MONTHS = int(os.environ.get("RETENTION_MEMBERS_MONTHS") or 0)
RETENTION_ENQUIRIES_MONTHS = int(os.environ.get("RETENTION_ENQUIRIES_MONTHS") or 0)
RETENTION_REGISTRATIONS_MONTHS = int(os.environ.get("RETENTION_REGISTRATIONS_MONTHS") or 0)

# The Django admin at /django-admin/. Always on in development; production opts in.
ADMIN_ENABLED = os.environ.get("DJANGO_ADMIN_ENABLED", "").strip().lower() == "true"

# Whether super administrators and sensitive roles must use two-step sign-in.
REQUIRE_TWO_FACTOR = os.environ.get("REQUIRE_TWO_FACTOR", "false").lower() == "true"
