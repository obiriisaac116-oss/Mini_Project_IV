"""Stock movement rules for spare parts used on repairs.

record_parts_used is the ONLY path that decrements stock. It locks the
spare-part row for the duration of the transaction, re-checks the
available quantity, writes the PartUsed snapshot row, and decrements
stock with an F() expression. A PostgreSQL CHECK constraint backs the
application check so stock can never go negative even under concurrent
writes.
"""

from django.db import IntegrityError, transaction
from django.db.models import Count, F

from .models import PartUsed, SparePart


class InsufficientStock(ValueError):
    pass


def record_parts_used(job_card, spare_part, quantity, recorded_by):
    """Consume stock for a repair and snapshot the price at use time."""
    if quantity < 1:
        raise ValueError("Quantity must be at least one.")
    try:
        with transaction.atomic():
            part = (SparePart.objects
                    .select_for_update()
                    .get(pk=spare_part.pk))
            if part.quantity_in_stock < quantity:
                raise InsufficientStock(
                    f"Only {part.quantity_in_stock} x {part.name} remain "
                    "in stock."
                )
            part.quantity_in_stock = F("quantity_in_stock") - quantity
            part.save(update_fields=["quantity_in_stock", "updated_at"])
            row = PartUsed.objects.create(
                job_card=job_card,
                spare_part=part,
                quantity=quantity,
                unit_price_at_use=part.unit_price,
                recorded_by=recorded_by,
            )
            part.refresh_from_db(fields=["quantity_in_stock"])
    except IntegrityError as error:
        raise InsufficientStock(
            "Stock changed while recording the part; please retry."
        ) from error
    return row


def remove_part_used(row):
    """Reverse a usage row (administrator correction) and restore stock."""
    with transaction.atomic():
        part = (SparePart.objects
                .select_for_update()
                .get(pk=row.spare_part_id))
        part.quantity_in_stock = F("quantity_in_stock") + row.quantity
        part.save(update_fields=["quantity_in_stock", "updated_at"])
        row.delete()
        part.refresh_from_db(fields=["quantity_in_stock"])


def parts_cost_for(job_card):
    """Total cost of parts actually used on a job card."""
    return sum(
        (row.line_total
         for row in job_card.parts_used.select_related("spare_part")),
        start=0,
    )


def most_used_parts(limit=10):
    """Parts with the highest number of recorded usage rows."""
    return (SparePart.objects
            .annotate(times_used=Count("used_records"))
            .filter(times_used__gt=0)
            .order_by("-times_used")[:limit])


def low_stock_parts():
    """Parts at or below their configured minimum stock level."""
    return [part for part in SparePart.objects.all()
            if part.is_low_stock]
