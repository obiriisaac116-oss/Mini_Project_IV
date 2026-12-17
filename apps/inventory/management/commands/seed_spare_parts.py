"""Seed the demonstration spare-parts catalogue. Idempotent."""

from django.core.management.base import BaseCommand

from apps.inventory.models import SparePart

PARTS = [
    ("Engine Oil 5W-30 (4L)", "OIL-5W30-4L", "62000.00", 24, 10),
    ("Oil Filter", "FLT-OIL-01", "15000.00", 40, 15),
    ("Front Brake Pad Set", "BRK-PAD-F", "85000.00", 12, 6),
    ("Rear Brake Pad Set", "BRK-PAD-R", "78000.00", 3, 6),   # low stock
    ("Brake Rotor (each)", "BRK-ROT-01", "120000.00", 2, 4),  # low stock
    ("Cabin Air Filter", "FLT-CAB-01", "25000.00", 18, 8),
    ("12V Battery 60Ah", "BAT-60AH", "320000.00", 6, 4),
    ("Shock Absorber (front)", "SUS-SHF-F", "180000.00", 4, 4),
    ("A/C Refrigerant R134a (kg)", "AC-R134A", "45000.00", 9, 5),
    ("Wiper Blade Pair", "WIP-BLD-PR", "18000.00", 2, 5),     # low stock
]


class Command(BaseCommand):
    help = "Seed the spare-parts catalogue."

    def handle(self, *args, **options):
        for name, number, price, stock, minimum in PARTS:
            part, created = SparePart.objects.update_or_create(
                part_number=number,
                defaults={"name": name, "unit_price": price,
                          "quantity_in_stock": stock,
                          "minimum_stock": minimum},
            )
            self.stdout.write(
                f"{'created' if created else 'updated'}: {part}"
            )
        self.stdout.write(self.style.SUCCESS("Spare parts seeded."))
