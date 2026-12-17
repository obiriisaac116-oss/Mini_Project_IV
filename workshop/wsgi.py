"""WSGI entry point for AutoCare Workshop."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "workshop.settings.prod")

application = get_wsgi_application()
