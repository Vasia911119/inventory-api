import os
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Variables already set in the system take priority over .env.
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.environ.get("SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "SECRET_KEY is not set. Copy .env.example to .env and set SECRET_KEY there."
    )

DEBUG = os.environ.get("DEBUG", "").strip().lower() == "true"

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if host.strip()
]

# Django's admin and sessions apps are left out on purpose:
# see docs/adr/0002-employee-as-user-model.md.
INSTALLED_APPS = [
    "employees",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "rest_framework",
    "health",
    "stock",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / (os.environ.get("DATABASE_PATH") or "db.sqlite3"),
        # Every transaction takes the write lock at the start, so that what it reads
        # cannot change before it writes.
        "OPTIONS": {"transaction_mode": "IMMEDIATE"},
    }
}

# Holds the login rate limit counters. In process memory: they reset on restart
# and are not shared between processes.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        # A full cache drops its least recently used entries. With the default of 300,
        # a client could reset the counters by trying many usernames.
        "OPTIONS": {"MAX_ENTRIES": 100_000},
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "employees.Employee"

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
        "OPTIONS": {"user_attributes": ["username"]},
    },
    {"NAME": "employees.validators.UsernameInPasswordValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

# How long an employee stays logged in after a login.
session_lifetime_hours = os.environ.get("SESSION_LIFETIME_HOURS") or "12"
if not session_lifetime_hours.isdecimal() or int(session_lifetime_hours) == 0:
    raise ImproperlyConfigured(
        "SESSION_LIFETIME_HOURS must be a whole number greater than zero."
    )
SESSION_LIFETIME = timedelta(hours=int(session_lifetime_hours))

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_TZ = True

REST_FRAMEWORK = {
    # Every endpoint requires a token unless it opts out explicitly.
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "employees.authentication.SessionTokenAuthentication"
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    # Trust no proxy: a client can forge X-Forwarded-For to avoid the login rate
    # limit. If the API runs behind proxies, set this to their number.
    "NUM_PROXIES": 0,
    # A request without authentication has no employee.
    "UNAUTHENTICATED_USER": None,
}
