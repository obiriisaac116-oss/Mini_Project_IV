"""Spare-part model for AutoCare Workshop.

Entity covered: 12 Spare Parts (catalogue side).

Stock-movement rules (Parts Used, entity 13) arrive with the inventory
stage: adding a part to a quotation must never reduce stock; stock is
decremented only when a mechanic records the part as actually used.
"""

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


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
        constraints = [
            models.CheckConstraint(
                check=Q(quantity_in_stock__gte=0),
                name="spare_part_stock_never_negative",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.part_number})"

    @property
    def is_low_stock(self):
        return self.quantity_in_stock <= self.minimum_stock


class PartUsed(models.Model):
    """Spare part actually consumed on a job card (entity 13).

    Stock is decremented only when these rows are created, never when a
    part merely appears on a quotation. unit_price_at_use snapshots the
    catalogue price at the moment of use so historical repair costs
    stay accurate after later price changes.
    """

    job_card = models.ForeignKey(
        "jobs.JobCard", on_delete=models.CASCADE, related_name="parts_used"
    )
    spare_part = models.ForeignKey(
        SparePart, on_delete=models.PROTECT, related_name="used_records"
    )
    quantity = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
    )
    unit_price_at_use = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    recorded_by = models.ForeignKey(
        "accounts.User", null=True,
        on_delete=models.SET_NULL, related_name="parts_recorded",
    )
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["recorded_at"]

    def __str__(self):
        return f"{self.quantity} x {self.spare_part} on job card #{self.job_card_id}"

    @property
    def line_total(self):
        return self.quantity * self.unit_price_at_use
