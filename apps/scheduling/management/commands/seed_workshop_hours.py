"""Seed workshop operating hours and one demonstration holiday.

Idempotent: update_or_create on the weekday / date keys.
"""

from datetime import date

from django.core.management.base import BaseCommand

from apps.scheduling.models import (WorkshopOperatingHours,
                                    WorkshopUnavailableDate)

WEEK = [
    (0, "08:00", "17:00", True),   # Monday
    (1, "08:00", "17:00", True),
    (2, "08:00", "17:00", True),
    (3, "08:00", "17:00", True),  # Thursday
    (4, "08:00", "17:00", True),  # Friday
    (5, "09:00", "14:00", True),  # Saturday
    (6, "08:00", "17:00", False),  # Sunday: closed
]

HOLIDAY = date(2027, 1, 1)


class Command(BaseCommand):
    help = "Seed workshop operating hours and demonstration holidays."

    def handle(self, *args, **options):
        for day, opening, closing, is_open in WEEK:
            hours, created = WorkshopOperatingHours.objects.update_or_create(
                day_of_week=day,
                defaults={
                    "opening_time": opening,
                    "closing_time": closing,
                    "is_open": is_open,
                },
            )
            self.stdout.write(
                f"{'created' if created else 'updated'}: {hours}"
            )
        blocked, created = WorkshopUnavailableDate.objects.get_or_create(
            date=HOLIDAY,
            defaults={"reason": "New Year holiday"},
        )
        self.stdout.write(
            f"{'created' if created else 'kept'}: {blocked}"
        )
        self.stdout.write(self.style.SUCCESS("Workshop calendar seeded."))
