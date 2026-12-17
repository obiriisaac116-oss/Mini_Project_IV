"""Create the demonstration service catalogue. Idempotent."""

from django.core.management.base import BaseCommand

from apps.services.models import Service

SERVICES = [
    {
        "name": "Engine Oil and Filter Change",
        "slug": "oil-filter-change",
        "description": (
            "Full-engine lubrication service using manufacturer-grade oil "
            "and a new filter, including a fluid top-up check."
        ),
        "base_price": "45000.00",
        "duration_minutes": 45,
    },
    {
        "name": "Brake Pad Replacement",
        "slug": "brake-pad-replacement",
        "description": (
            "Inspection of the braking system and replacement of worn "
            "brake pads on the front or rear axle."
        ),
        "base_price": "120000.00",
        "duration_minutes": 90,
    },
    {
        "name": "Tyre Rotation and Balancing",
        "slug": "tyre-rotation-balancing",
        "description": (
            "Rotating tyres between axles and rebalancing each wheel for "
            "even wear and a smooth ride."
        ),
        "base_price": "35000.00",
        "duration_minutes": 60,
    },
    {
        "name": "Battery Check and Replacement",
        "slug": "battery-check-replacement",
        "description": (
            "Load-testing the battery and charging system, with "
            "replacement when capacity is below specification."
        ),
        "base_price": "30000.00",
        "duration_minutes": 30,
    },
    {
        "name": "Air Conditioning Service",
        "slug": "air-conditioning-service",
        "description": (
            "Re-gassing the air-conditioning system, checking for leaks "
            "and sanitising the cabin filter."
        ),
        "base_price": "95000.00",
        "duration_minutes": 120,
    },
    {
        "name": "Full Service Inspection",
        "slug": "full-service-inspection",
        "description": (
            "A multi-point mechanical and electrical inspection covering "
            "suspension, steering, lights, fluids and diagnostics."
        ),
        "base_price": "60000.00",
        "duration_minutes": 120,
    },
    {
        "name": "Engine Diagnostics",
        "slug": "engine-diagnostics",
        "description": (
            "Computerised fault-code reading plus a mechanic's hands-on "
            "assessment, reported before any repair work begins."
        ),
        "base_price": "50000.00",
        "duration_minutes": 60,
    },
    {
        "name": "Suspension Repair",
        "slug": "suspension-repair",
        "description": (
            "Inspection and repair of shock absorbers, bushes and "
            "suspension joints. Repair costs are quoted after inspection."
        ),
        "base_price": "150000.00",
        "duration_minutes": 180,
    },
]


class Command(BaseCommand):
    help = "Seed the demonstration service catalogue."

    def handle(self, *args, **options):
        for item in SERVICES:
            service, created = Service.objects.update_or_create(
                slug=item["slug"],
                defaults={**item, "is_active": True},
            )
            self.stdout.write(
                f"{'created' if created else 'updated'}: {service.name}"
            )
        self.stdout.write(self.style.SUCCESS("Service catalogue seeded."))
