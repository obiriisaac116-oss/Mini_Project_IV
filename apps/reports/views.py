"""Report dashboard views and export endpoints."""

import json

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from apps.accounts.decorators import customer_required
from apps.jobs.models import JobCard
from apps.scheduling.models import Appointment

from . import exports, queries


def admin_required(view):
    from functools import wraps

    from django.contrib import messages

    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if not (request.user.is_staff or request.user.role == "administrator"):
            messages.warning(request, "That page is for administrators.")
            return redirect("accounts:dashboard_redirect")
        return view(request, *args, **kwargs)

    return wrapper


# ── Administrator dashboard ───────────────────────────────────────────────────

@admin_required
def admin_dashboard(request):
    counts = queries.appointment_counts()
    fin = queries.financial_summary()
    trend = queries.appointment_trend("daily", 30)
    rev_month = queries.revenue_by_period("monthly", 6)
    mech = queries.mechanic_performance()
    low = queries.low_stock()
    top_used = queries.most_used_parts(5)
    rev_service = queries.revenue_by_service()

    # Serialise for Chart.js
    trend_labels = [str(r["period"])[:10] for r in trend]
    trend_data = [r["count"] for r in trend]
    rev_labels = [str(r["period"])[:10] for r in rev_month]
    rev_data = [float(r["total"]) for r in rev_month]
    service_labels = [r["service_name"] or "Other" for r in rev_service]
    service_data = [float(r["total"]) for r in rev_service]

    return render(request, "reports/admin_dashboard.html", {
        "counts": counts, "fin": fin, "mech": mech,
        "low_stock": low, "top_used": top_used,
        "trend_labels": json.dumps(trend_labels),
        "trend_data": json.dumps(trend_data),
        "rev_labels": json.dumps(rev_labels),
        "rev_data": json.dumps(rev_data),
        "service_labels": json.dumps(service_labels),
        "service_data": json.dumps(service_data),
    })


# ── Appointment reports ───────────────────────────────────────────────────────

@admin_required
def appointments_report(request):
    counts = queries.appointment_counts()
    trend_daily = queries.appointment_trend("daily", 30)
    trend_weekly = queries.appointment_trend("weekly", 12)
    trend_monthly = queries.appointment_trend("monthly", 12)
    busiest = queries.busiest_days()
    status_dist = queries.status_distribution()
    services = queries.most_requested_services()
    return render(request, "reports/appointments.html", {
        "counts": counts, "trend_daily": trend_daily,
        "trend_weekly": trend_weekly, "trend_monthly": trend_monthly,
        "busiest": busiest, "status_dist": status_dist,
        "services": services,
    })


@admin_required
def appointments_excel(request):
    return exports.export_appointments_excel(
        queries.appointment_counts(),
        queries.appointment_trend("daily", 30),
        queries.most_requested_services(),
    )


@admin_required
def appointments_pdf(request):
    return exports.export_appointments_pdf(
        queries.appointment_counts(),
        queries.appointment_trend("daily", 30),
        queries.most_requested_services(),
    )


# ── Financial reports ─────────────────────────────────────────────────────────

@admin_required
def financial_report(request):
    summary = queries.financial_summary()
    by_period = queries.revenue_by_period("monthly", 12)
    by_service = queries.revenue_by_service()
    invoice_rows = queries.invoice_list_report()
    return render(request, "reports/financial.html", {
        "summary": summary, "by_period": by_period,
        "by_service": by_service, "invoice_rows": invoice_rows,
    })


@admin_required
def financial_excel(request):
    return exports.export_financial_excel(
        queries.financial_summary(),
        queries.revenue_by_period("monthly", 12),
        queries.revenue_by_service(),
        queries.invoice_list_report(),
    )


@admin_required
def financial_pdf(request):
    return exports.export_financial_pdf(
        queries.financial_summary(),
        queries.revenue_by_period("monthly", 12),
        queries.revenue_by_service(),
    )


# ── Mechanic performance ──────────────────────────────────────────────────────

@admin_required
def mechanics_report(request):
    rows = queries.mechanic_performance()
    return render(request, "reports/mechanics.html", {"rows": rows})


@admin_required
def mechanics_excel(request):
    return exports.export_mechanics_excel(queries.mechanic_performance())


@admin_required
def mechanics_pdf(request):
    return exports.export_mechanics_pdf(queries.mechanic_performance())


# ── Inventory reports ─────────────────────────────────────────────────────────

@admin_required
def inventory_report(request):
    stock = queries.inventory_stock()
    low = queries.low_stock()
    top = queries.most_used_parts()
    return render(request, "reports/inventory.html", {
        "stock": stock, "low": low, "top": top,
    })


@admin_required
def inventory_excel(request):
    return exports.export_inventory_excel(
        queries.inventory_stock(),
        queries.low_stock(),
        queries.most_used_parts(),
    )


@admin_required
def inventory_pdf(request):
    return exports.export_inventory_pdf(
        queries.inventory_stock(),
        queries.low_stock(),
    )


# ── Customer activity ─────────────────────────────────────────────────────────

@admin_required
def customers_report(request):
    rows = queries.customer_activity()
    return render(request, "reports/customers.html", {"rows": rows})


@admin_required
def customers_excel(request):
    return exports.export_customers_excel(queries.customer_activity())


@admin_required
def customers_pdf(request):
    return exports.export_customers_pdf(queries.customer_activity())


# ── Customer vehicle service history ─────────────────────────────────────────

@customer_required
def service_history(request, vehicle_pk):
    from apps.vehicles.models import Vehicle

    from django.shortcuts import get_object_or_404

    vehicle = get_object_or_404(
        Vehicle, pk=vehicle_pk,
        owner=request.user.customer_profile,
    )
    appointments = (Appointment.objects
                    .filter(vehicle=vehicle)
                    .select_related("service")
                    .prefetch_related(
                        "job_card__updates",
                        "job_card__parts_used__spare_part",
                        "job_card__quotations__items__spare_part",
                        "job_card__invoice__payments",
                        "job_card__review",
                    ).order_by("-appointment_date"))
    return render(request, "reports/service_history.html", {
        "vehicle": vehicle, "appointments": appointments,
    })
