"""Run once after every production deploy.

Creates the superuser (from environment variables) and seeds all
demonstration data if no service catalogue exists yet. Safe to run
multiple times — every operation is idempotent.

Render invokes this via the buildCommand in render.yaml.
"""

import os

from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Idempotent production bootstrap: superuser + seed data."

    def handle(self, *args, **options):
        self._create_superuser()
        self._seed_data()

    def _create_superuser(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()

        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "group13admin")
        email = os.environ.get(
            "DJANGO_SUPERUSER_EMAIL", "group13admin@autocare.local"
        )
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")

        if not password:
            self.stdout.write(
                "DJANGO_SUPERUSER_PASSWORD not set — skipping superuser creation."
            )
            return

        if User.objects.filter(username=username).exists():
            self.stdout.write(f"Superuser '{username}' already exists.")
            return

        User.objects.create_superuser(
            username=username, email=email, password=password
        )
        self.stdout.write(
            self.style.SUCCESS(f"Superuser '{username}' created.")
        )

    def _seed_data(self):
        from apps.services.models import Service

        if Service.objects.exists():
            self.stdout.write("Seed data already present — skipping.")
            return

        self.stdout.write("Seeding demonstration data …")
        call_command("seed_all", verbosity=0)
        self.stdout.write(self.style.SUCCESS("Seed data loaded."))
