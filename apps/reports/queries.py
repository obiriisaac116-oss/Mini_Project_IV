"""All report queries in one place.

Each function returns plain Python data (dicts, lists, numbers) so the
views, the Excel exporter and the PDF exporter all consume the same
source without repeating ORM code.
"""

from datetime import date, timedelta

from django.db.models import (Avg, Case, Count, DecimalField, F, OuterRef,
                               Q, Subquery, Sum, Value, When)
from django.db.models.functions import TruncDay, TruncMonth, TruncWeek

from apps.billing.models import Invoice, Payment
from apps.inventory.models import PartUsed, SparePart
from apps.jobs.models import JobCard, MechanicAssignment
from apps.reviews.models import Review
from apps.scheduling.models import Appointment
from apps.services.models import Service


# ── helpers ──────────────────────────────────────────────────────────────────

def _today():
    return date.today()


def _week_start():
    t = _today()
    return t - timedelta(days=t.weekday())


def _month_start():
    t = _today()
    return t.replace(day=1)


# ── appointment reports ───────────────────────────────────────────────────────

def appointment_counts():
    qs = Appointment.objects.aggregate(
        total=Count("pk"),
        pending=Count("pk", filter=Q(status="pending")),
        approved=Count("pk", filter=Q(status="approved")),
        completed=Count("pk", filter=Q(status="completed")),
        cancelled=Count("pk", filter=Q(status="cancelled")),
        rejected=Count("pk", filter=Q(status="rejected")),
    )
    return qs


def appointment_trend(period="daily", days=30):
    since = _today() - timedelta(days=days)
    trunc = {"daily": TruncDay, "weekly": TruncWeek, "monthly": TruncMonth}[period]
    qs = (Appointment.objects
          .filter(appointment_date__gte=since)
          .annotate(period=trunc("appointment_date"))
          .values("period")
          .annotate(count=Count("pk"))
          .order_by("period"))
    return list(qs)


def busiest_days():
    return list(
        Appointment.objects
        .values("appointment_date")
        .annotate(count=Count("pk"))
        .order_by("-count")[:10]
    )


def status_distribution():
    return list(
        Appointment.objects
        .values("status")
        .annotate(count=Count("pk"))
        .order_by("-count")
    )


def most_requested_services():
    return list(
        Appointment.objects
        .values(name=F("service__name"))
        .annotate(count=Count("pk"))
        .order_by("-count")[:10]
    )


# ── financial reports ─────────────────────────────────────────────────────────

def _invoice_states():
    invoices = list(Invoice.objects.prefetch_related("payments"))
    paid, partial, unpaid = [], [], []
    for inv in invoices:
        s = inv.payment_state
        if s == "paid":
            paid.append(inv)
        elif s == "partial":
            partial.append(inv)
        else:
            unpaid.append(inv)
    return invoices, paid, partial, unpaid


def financial_summary():
    total_received = (Payment.objects.aggregate(
        total=Sum("amount"))["total"] or 0)
    today_received = (Payment.objects.filter(
        received_at__date=_today())
        .aggregate(total=Sum("amount"))["total"] or 0)
    week_received = (Payment.objects.filter(
        received_at__date__gte=_week_start())
        .aggregate(total=Sum("amount"))["total"] or 0)
    month_received = (Payment.objects.filter(
        received_at__date__gte=_month_start())
        .aggregate(total=Sum("amount"))["total"] or 0)
    invoices, paid, partial, unpaid = _invoice_states()
    outstanding = sum((inv.balance for inv in invoices if inv.balance > 0),
                      start=0)
    return {
        "total_received": total_received,
        "today_received": today_received,
        "week_received": week_received,
        "month_received": month_received,
        "paid_count": len(paid),
        "partial_count": len(partial),
        "unpaid_count": len(unpaid),
        "outstanding": outstanding,
    }


def revenue_by_period(period="monthly", months=6):
    since = _today() - timedelta(days=months * 30)
    trunc = {"daily": TruncDay, "weekly": TruncWeek,
             "monthly": TruncMonth}[period]
    qs = (Payment.objects
          .filter(received_at__date__gte=since)
          .annotate(period=trunc("received_at"))
          .values("period")
          .annotate(total=Sum("amount"))
          .order_by("period"))
    return list(qs)


def revenue_by_service():
    return list(
        Payment.objects
        .values(service_name=F(
            "invoice__job_card__appointment__service__name"))
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )


def invoice_list_report():
    invoices = list(Invoice.objects.select_related(
        "job_card__appointment__vehicle",
        "job_card__appointment__service",
        "generated_by",
    ).prefetch_related("payments"))
    return [
        {
            "invoice_number": inv.invoice_number,
            "vehicle": str(inv.job_card.appointment.vehicle),
            "service": str(inv.job_card.appointment.service),
            "total": inv.total,
            "amount_paid": inv.amount_paid,
            "balance": inv.balance,
            "state": inv.payment_state,
            "generated_at": inv.generated_at,
        }
        for inv in invoices
    ]


# ── mechanic performance ──────────────────────────────────────────────────────

def mechanic_performance():
    from django.contrib.auth import get_user_model

    User = get_user_model()
    mechanics = User.objects.filter(groups__name="Mechanics", is_active=True)
    rows = []
    for mech in mechanics:
        assigned = MechanicAssignment.objects.filter(
            mechanic=mech).values_list("appointment_id", flat=True)
        cards = JobCard.objects.filter(appointment_id__in=assigned)
        rows.append({
            "mechanic": mech.get_full_name() or mech.username,
            "total_assigned": len(assigned),
            "completed": cards.filter(
                status__in=["completed", "ready_for_collection"]).count(),
            "in_progress": cards.filter(status="repair_in_progress").count(),
            "pending": cards.filter(
                status__in=["awaiting_inspection",
                             "inspection_completed",
                             "awaiting_customer_approval"]).count(),
        })
    return rows


# ── inventory reports ─────────────────────────────────────────────────────────

def inventory_stock():
    return list(
        SparePart.objects
        .annotate(times_used=Count("used_records"))
        .values("name", "part_number", "unit_price",
                "quantity_in_stock", "minimum_stock", "times_used")
        .order_by("name")
    )


def low_stock():
    return list(
        SparePart.objects.filter(
            quantity_in_stock__lte=F("minimum_stock"))
        .values("name", "part_number", "quantity_in_stock", "minimum_stock")
        .order_by("quantity_in_stock")
    )


def most_used_parts(limit=10):
    return list(
        SparePart.objects
        .annotate(times_used=Count("used_records"))
        .filter(times_used__gt=0)
        .values("name", "part_number", "times_used")
        .order_by("-times_used")[:limit]
    )


# ── customer activity ─────────────────────────────────────────────────────────

def customer_activity():
    from apps.accounts.models import Customer

    rows = []
    for customer in Customer.objects.select_related("user"):
        apts = Appointment.objects.filter(vehicle__owner=customer)
        avg = (Review.objects
               .filter(job_card__appointment__vehicle__owner=customer)
               .aggregate(avg=Avg("rating"))["avg"])
        rows.append({
            "customer": customer.user.get_full_name() or customer.user.username,
            "email": customer.user.email,
            "total_appointments": apts.count(),
            "completed": apts.filter(status="completed").count(),
            "avg_rating": round(float(avg), 1) if avg else None,
        })
    return sorted(rows, key=lambda r: r["total_appointments"], reverse=True)
