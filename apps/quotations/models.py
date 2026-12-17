"""Quotation models for AutoCare Workshop.

Entities covered: 10 Quotations, 11 Quotation Items.

- One job card can hold several quotation versions; declined or
  revised versions are preserved, never deleted. Preparing a new
  version supersedes the previous awaiting-customer version.
- QuotationItem stores quantity and quoted_unit_price as a snapshot of
  the spare part's price at quotation time, so later price changes
  never rewrite history.
- The quotation total is labour plus item lines; it is computed, not
  stored, so it can never drift from the item rows.
"""

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Quotation(models.Model):
    STATUS_PENDING_REVIEW = "pending_review"
    STATUS_AWAITING_CUSTOMER = "awaiting_customer"
    STATUS_ACCEPTED = "accepted"
    STATUS_DECLINED = "declined"
    STATUS_SUPERSEDED = "superseded"

    STATUS_CHOICES = [
        (STATUS_PENDING_REVIEW, "Pending Review"),
        (STATUS_AWAITING_CUSTOMER, "Awaiting Customer"),
        (STATUS_ACCEPTED, "Accepted"),
        (STATUS_DECLINED, "Declined"),
        (STATUS_SUPERSEDED, "Superseded"),
    ]

    job_card = models.ForeignKey(
        "jobs.JobCard", on_delete=models.CASCADE, related_name="quotations"
    )
    version = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES,
                              default=STATUS_PENDING_REVIEW)
    labour_cost = models.DecimalField(
        max_digits=10, decimal_places=2, default=0,
        validators=[MinValueValidator(0)],
    )
    notes = models.TextField(blank=True)
    prepared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True,
        on_delete=models.SET_NULL, related_name="prepared_quotations",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True,
        on_delete=models.SET_NULL, related_name="reviewed_quotations",
    )
    prepared_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["job_card", "-version"]
        constraints = [
            models.UniqueConstraint(
                fields=["job_card", "version"],
                name="unique_quotation_version_per_job_card",
            ),
        ]

    def __str__(self):
        return (f"Quotation v{self.version} for job card "
                f"#{self.job_card_id} ({self.get_status_display()})")

    @property
    def parts_cost(self):
        return sum(item.line_total for item in self.items.all())

    @property
    def total(self):
        return self.labour_cost + self.parts_cost


class QuotationItem(models.Model):
    quotation = models.ForeignKey(
        Quotation, on_delete=models.CASCADE, related_name="items"
    )
    spare_part = models.ForeignKey(
        "inventory.SparePart", on_delete=models.PROTECT,
        related_name="quotation_items",
    )
    quantity = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)],
    )
    quoted_unit_price = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["quotation", "spare_part"],
                name="unique_part_per_quotation",
            ),
        ]

    def __str__(self):
        return f"{self.quantity} x {self.spare_part}"

    @property
    def line_total(self):
        return self.quantity * self.quoted_unit_price
