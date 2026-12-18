"""Invoice generation and payment recording rules.

All money-affecting writes go through these functions so totals,
receipt numbering and overpayment protection behave identically from
the admin site, the dashboards and any future API.
"""

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Invoice, Payment

COMPLETED_JOB_STATUSES = ("completed", "ready_for_collection")


class BillingError(ValueError):
    pass


def _next_number(prefix, model, field):
    with transaction.atomic():
        last = (model.objects.select_for_update()
                .order_by(f"-{field}").first())
        sequence = 1 if last is None else int(str(getattr(last, field))
                                              .split("-")[-1]) + 1
        number = f"{prefix}-{sequence:06d}"
        # Guard against gaps caused by manual deletes.
        while model.objects.filter(**{field: number}).exists():
            sequence += 1
            number = f"{prefix}-{sequence:06d}"
        return number


def generate_invoice(job_card, generated_by):
    """Create the final invoice for a completed repair job."""
    existing = getattr(job_card, "invoice", None)
    if existing is not None:
        return existing, "This job card already has its final invoice."
    if job_card.status not in COMPLETED_JOB_STATUSES:
        return None, ("Invoices are generated only for completed or "
                      "ready-for-collection jobs.")
    try:
        with transaction.atomic():
            invoice = Invoice.objects.create(
                job_card=job_card,
                invoice_number=_next_number("INV", Invoice, "invoice_number"),
                generated_by=generated_by,
            )
    except IntegrityError:
        return (getattr(job_card, "invoice", None),
                "The invoice was created moments earlier.")
    from apps.notifications.services import notify

    notify(invoice.customer.user, "Invoice generated",
           f"Invoice {invoice.invoice_number} for {invoice.total} has "
           "been issued for your completed repair.",
           "/dashboard/billing/")
    return invoice, None


def record_payment(invoice, amount, method, received_by,
                   transaction_reference=""):
    """Record a payment, refusing amounts beyond the outstanding balance."""
    if amount <= 0:
        raise BillingError("Payment amount must be greater than zero.")
    if method not in dict(Payment.METHOD_CHOICES):
        raise BillingError("Choose a valid payment method.")
    try:
        with transaction.atomic():
            locked = Invoice.objects.select_for_update().get(pk=invoice.pk)
            paid = sum((p.amount for p in locked.payments.all()), start=0)
            outstanding = locked.total - paid
            if amount > outstanding:
                raise BillingError(
                    f"Outstanding balance is {outstanding}; "
                    f"recording {amount} would overpay the invoice."
                )
            row = Payment.objects.create(
                invoice=locked,
                amount=amount,
                method=method,
                transaction_reference=transaction_reference,
                receipt_number=_next_number(
                    "RCP", Payment, "receipt_number"),
                received_by=received_by,
            )
    except IntegrityError as error:
        raise BillingError("Payment could not be recorded; please retry."
                           ) from error
    from apps.notifications.services import notify

    notify(invoice.customer.user, "Payment recorded",
           f"Payment of {amount} received by "
           f"{dict(Payment.METHOD_CHOICES)[method]}; receipt "
           f"{row.receipt_number}. Outstanding balance now "
           f"{Invoice.objects.get(pk=invoice.pk).balance}.",
           "/dashboard/billing/")
    return row
