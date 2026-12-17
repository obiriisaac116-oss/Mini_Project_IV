"""Home page, customer registration, and role dashboard routing."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import CustomerRegistrationForm


def home(request):
    """Public home page. Services browsing arrives in the services stage."""
    return render(request, "home.html")


def register(request):
    """Customer self-registration."""
    if request.user.is_authenticated:
        return redirect("accounts:dashboard_redirect")

    form = CustomerRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)  # logs the new customer in immediately
        messages.success(
            request, "Welcome to AutoCare Workshop! Your account is ready."
        )
        return redirect("accounts:customer_dashboard")

    return render(request, "accounts/register.html", {"form": form})


@login_required
def dashboard_redirect(request):
    """Send each logged-in user to the dashboard matching their role."""
    role = request.user.role
    if role == "mechanic":
        return redirect("accounts:mechanic_dashboard")
    if role == "customer":
        return redirect("accounts:customer_dashboard")
    # Administrators and any staff account without a role group.
    return redirect("accounts:admin_dashboard")


@login_required
def customer_dashboard(request):
    if request.user.role != "customer":
        messages.warning(request, "That dashboard is for customer accounts.")
        return redirect("accounts:dashboard_redirect")
    from datetime import date

    from apps.scheduling.models import Appointment
    from apps.quotations.models import Quotation
    from apps.billing.models import Invoice

    customer = request.user.customer_profile
    upcoming_count = Appointment.objects.filter(
        vehicle__owner=customer,
        appointment_date__gte=date.today(),
        status__in=Appointment.HOLDING_STATUSES,
    ).count()
    open_quotations = Quotation.objects.filter(
        job_card__appointment__vehicle__owner=customer,
        status=Quotation.STATUS_AWAITING_CUSTOMER,
    ).count()
    unpaid_invoices = sum(
        1 for invoice in Invoice.objects
        .filter(job_card__appointment__vehicle__owner=customer)
        if invoice.payment_state != "paid"
    )
    return render(
        request,
        "accounts/customer_dashboard.html",
        {"upcoming_count": upcoming_count,
         "open_quotations": open_quotations,
         "unpaid_invoices": unpaid_invoices},
    )


@login_required
def mechanic_dashboard(request):
    if request.user.role != "mechanic":
        messages.warning(request, "That dashboard is for mechanic accounts.")
        return redirect("accounts:dashboard_redirect")
    from apps.jobs.models import JobCard

    active_jobs = JobCard.objects.filter(
        appointment__assignments__is_active=True,
        appointment__assignments__mechanic=request.user,
    ).count()
    past_jobs = (
        JobCard.objects
        .filter(appointment__assignments__mechanic=request.user,
                appointment__assignments__is_active=False)
        .distinct().count()
    )
    return render(request, "accounts/mechanic_dashboard.html", {
        "active_jobs": active_jobs, "past_jobs": past_jobs,
    })


@login_required
def admin_dashboard(request):
    if not (request.user.is_staff or request.user.role == "administrator"):
        messages.warning(
            request, "That dashboard is for administrator accounts."
        )
        return redirect("accounts:dashboard_redirect")
    return render(request, "accounts/admin_dashboard.html")
