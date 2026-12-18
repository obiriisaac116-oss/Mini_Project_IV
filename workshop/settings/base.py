"""Settings shared by every environment of AutoCare Workshop.

Sensitive values (secret key, database credentials) are read from
environment variables loaded from the .env file, which is never committed
to version control. Development overrides live in dev.py and production
overrides live in prod.py.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Mini_Project/ root: settings/base.py -> settings/ -> workshop/ -> project root.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Loads Mini_Project/.env when present; harmless when absent (production).
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-only-unsafe-secret-key")
DEBUG = os.getenv("DJANGO_DEBUG", "False").lower() == "true"

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if host.strip()
]

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin.strip()
]

DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

# The eleven project apps. Each maps to part of the agreed 19-entity design.
LOCAL_APPS = [
    "apps.accounts",        # 1 Users, 2 Customers, authentication, role dashboards
    "apps.vehicles",        # 3 Vehicles + service history views
    "apps.services",        # 4 Services catalogue (public + admin management)
    "apps.scheduling",      # 5 Appointments, 9 Appointment History,
                            # 18 Operating Hours, 19 Unavailable Dates
    "apps.jobs",            # 6 Mechanic Assignments, 7 Job Cards, 8 Job Updates
    "apps.quotations",      # 10 Quotations, 11 Quotation Items
    "apps.inventory",       # 12 Spare Parts, 13 Parts Used
    "apps.billing",         # 14 Invoices, 15 Payments
    "apps.reviews",         # 16 Reviews and Ratings
    "apps.notifications",   # 17 Notifications
    "apps.reports",         # Dashboards, analytics, Excel/PDF exports
]

INSTALLED_APPS = DJANGO_APPS + LOCAL_APPS

# Custom user model: roles come ONLY from Django Groups and Permissions.
AUTH_USER_MODEL = "accounts.User"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "workshop.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.notifications.context.unread_notifications",
            ],
        },
    },
]

WSGI_APPLICATION = "workshop.wsgi.application"

# PostgreSQL via psycopg 3. Credentials never live in source code.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("DB_NAME", "workshop_db"),
        "USER": os.getenv("DB_USER", "workshop_user"),
        "PASSWORD": os.getenv("DB_PASSWORD", ""),
        "HOST": os.getenv("DB_HOST", "127.0.0.1"),
        "PORT": os.getenv("DB_PORT", "5432"),
        "CONN_MAX_AGE": 60,
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = os.getenv("DJANGO_TIME_ZONE", "UTC")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
# collectstatic output for production deployments.
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:dashboard_redirect"
LOGOUT_REDIRECT_URL = "home"
