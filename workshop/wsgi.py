"""WSGI entry point for AutoCare Workshop."""

import os

from django.core.wsgi import get_wsgi_application

# Production by default; local dev overrides via DJANGO_SETTINGS_MODULE in .env
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "workshop.settings.prod")

application = get_wsgi_application()
