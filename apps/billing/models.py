"""Billing models for AutoCare Workshop.

Entities covered: 14 Invoices, 15 Payments.

- Each job card carries at most one final invoice (OneToOneField).
- Amount paid and outstanding balance are NEVER stored; they are
  aggregated from payment rows so they can never disagree with the
  records. The invoice total is labour plus parts-used cost, both read
  from their source records (which themselves keep price snapshots).
- Payments support Cash and Mobile Money, optional transaction
  references, and unique auto-generated receipt numbers.
"""

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Invoice(models.Model):
    job_card = models.OneToOneField(
        "jobs.JobCard", on_delete=models.CASCADE, related_name="invoice"
    )
    invoice_number = models.CharField(max_length=20, unique=True)
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True,
        on_delete=models.SET_NULL, related_name="invoices_generated",
    )
    generated_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-generated_at"]

    def __str__(self):
        return self.invoice_number

    @property
    def customer(self):
        return self.job_card.customer

    @property
    def labour_cost(self):
        return self.job_card.labour_cost

    @property
    def parts_cost(self):
        return self.job_card.parts_cost

    @property
    def total(self):
        return self.labour_cost + self.parts_cost

    @property
    def amount_paid(self):
        return sum((p.amount for p in self.payments.all()), start=0)

    @property
    def balance(self):
        return self.total - self.amount_paid

    @property
    def payment_state(self):
        if self.payments.count() == 0:
            return "unpaid"
        return "paid" if self.balance <= 0 else "partial"


class Payment(models.Model):
    METHOD_CASH = "cash"
    METHOD_MOBILE_MONEY = "mobile_money"

    METHOD_CHOICES = [
        (METHOD_CASH, "Cash"),
        (METHOD_MOBILE_MONEY, "Mobile Money"),
    ]

    invoice = models.ForeignKey(
        Invoice, on_delete=models.CASCADE, related_name="payments"
    )
    amount = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    method = models.CharField(max_length=20, choices=METHOD_CHOICES)
    transaction_reference = models.CharField(max_length=60, blank=True)
    receipt_number = models.CharField(max_length=20, unique=True)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True,
        on_delete=models.SET_NULL, related_name="payments_received",
    )
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]
        constraints = [
            models.CheckConstraint(
                check=models.Q(amount__gt=0), name="payment_amount_positive",
            ),
        ]

    def __str__(self):
        return f"{self.receipt_number} ({self.amount})"
