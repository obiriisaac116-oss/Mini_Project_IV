"""Development settings: local PostgreSQL, debugging, console e-mails."""

from .base import *  # noqa: F401,F403

DEBUG = True

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

# Password-reset e-mails print to the runserver console during development.
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
