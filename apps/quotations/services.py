"""Quotation workflow rules shared by views and the admin site."""

from django.db import transaction
from django.utils import timezone

from .models import Quotation, QuotationItem


def next_version(job_card):
    latest = (Quotation.objects.filter(job_card=job_card)
              .order_by("-version").values_list("version", flat=True).first())
    return (latest or 0) + 1


def create_quotation(job_card, prepared_by, labour_cost, items, notes=""):
    """Prepare a quotation version, snapshotting current part prices.

    `items` is an iterable of (spare_part, quantity). Any quotation
    still awaiting the customer is marked superseded; declined versions
    stay untouched for history. Stock quantities are never touched.
    """
    version = next_version(job_card)
    with transaction.atomic():
        Quotation.objects.filter(
            job_card=job_card,
            status__in=[Quotation.STATUS_PENDING_REVIEW,
                        Quotation.STATUS_AWAITING_CUSTOMER],
        ).update(status=Quotation.STATUS_SUPERSEDED)
        quotation = Quotation.objects.create(
            job_card=job_card,
            version=version,
            labour_cost=labour_cost,
            notes=notes,
            prepared_by=prepared_by,
        )
        for spare_part, quantity in items:
            QuotationItem.objects.create(
                quotation=quotation,
                spare_part=spare_part,
                quantity=quantity,
                quoted_unit_price=spare_part.unit_price,
            )
    from apps.notifications.services import notify_role

    notify_role("Administrators", "Quotation pending review",
                f"Quotation version {version} for job card "
                f"#{job_card.pk} awaits administrator review.",
                "/admin/quotations/quotation/")
    return quotation


def review_quotation(quotation, reviewed_by, approve, note=""):
    """Administrator review: send to the customer or decline."""
    if quotation.status != Quotation.STATUS_PENDING_REVIEW:
        return quotation, "Only quotations pending review can be reviewed."
    quotation.status = (
        Quotation.STATUS_AWAITING_CUSTOMER if approve
        else Quotation.STATUS_DECLINED
    )
    quotation.reviewed_by = reviewed_by
    quotation.reviewed_at = timezone.now()
    if note:
        quotation.notes = (quotation.notes + "\n" + note).strip()
    quotation.save(update_fields=["status", "reviewed_by", "reviewed_at",
                                   "notes"])
    from apps.notifications.services import notify

    job_card = quotation.job_card
    if approve:
        notify(job_card.customer.user, "Quotation available",
               f"Quotation version {quotation.version} totalling "
               f"{quotation.total} is waiting for your decision.",
               "/dashboard/quotations/")
    return quotation, None


def respond_quotation(quotation, accepted):
    """Customer decision on a quotation awaiting their response."""
    if quotation.status != Quotation.STATUS_AWAITING_CUSTOMER:
        return quotation, "This quotation is not awaiting your response."
    quotation.status = (Quotation.STATUS_ACCEPTED if accepted
                        else Quotation.STATUS_DECLINED)
    quotation.responded_at = timezone.now()
    quotation.save(update_fields=["status", "responded_at"])
    if accepted:
        # Keep the job card's labour cost aligned with what the customer
        # approved, so the final invoice reflects the accepted quotation.
        job_card = quotation.job_card
        job_card.labour_cost = quotation.labour_cost
        job_card.save(update_fields=["labour_cost", "updated_at"])
    from apps.notifications.services import (notify_active_mechanic,
                                              notify_role)

    job_card = quotation.job_card
    outcome = ("accepted" if accepted else "declined")
    message = (f"The customer {outcome} quotation version "
               f"{quotation.version} (total {quotation.total}).")
    notify_role("Administrators", f"Quotation {outcome}", message)
    notify_active_mechanic(job_card, f"Quotation {outcome}", message)
    return quotation, None


def quotation_accepted_for(job_card):
    """True when the job card carries an accepted quotation version."""
    return Quotation.objects.filter(
        job_card=job_card, status=Quotation.STATUS_ACCEPTED
    ).exists()
