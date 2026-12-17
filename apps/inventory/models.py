"""Spare-part model for AutoCare Workshop.

Entity covered: 12 Spare Parts (catalogue side).

Stock-movement rules (Parts Used, entity 13) arrive with the inventory
stage: adding a part to a quotation must never reduce stock; stock is
decremented only when a mechanic records the part as actually used.
"""

from django.core.validators import MinValueValidator
from django.db import models


class SparePart(models.Model):
    name = models.CharField(max_length=100, unique=True)
    part_number = models.CharField(max_length=40, unique=True)
    unit_price = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    quantity_in_stock = models.PositiveIntegerField(default=0)
    minimum_stock = models.PositiveSmallIntegerField(
        default=5, help_text="At or below this level the part counts as low stock.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.part_number})"

    @property
    def is_low_stock(self):
        return self.quantity_in_stock <= self.minimum_stock
