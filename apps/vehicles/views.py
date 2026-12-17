"""Customer vehicle management views.

Access rules enforced here:
- Only authenticated users with the Customers role reach these views.
- Every query is scoped to request.user.customer_profile, so a customer
  can never list or edit another customer's vehicle.
"""

from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import VehicleForm
from .models import Vehicle


def customer_required(view):
    """Allow only customer-role users; others bounce to their dashboard."""

    @wraps(view)
    @login_required
    def wrapper(request, *args, **kwargs):
        if request.user.role != "customer":
            messages.warning(request, "That page is for customer accounts.")
            return redirect("accounts:dashboard_redirect")
        return view(request, *args, **kwargs)

    return wrapper


@customer_required
def vehicle_list(request):
    vehicles = request.user.customer_profile.vehicles.all()
    return render(request, "vehicles/list.html", {"vehicles": vehicles})


@customer_required
def vehicle_create(request):
    form = VehicleForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        vehicle = form.save(commit=False)
        vehicle.owner = request.user.customer_profile
        vehicle.save()
        messages.success(request, f"Vehicle {vehicle} registered.")
        return redirect("vehicles:list")
    return render(
        request,
        "vehicles/form.html",
        {"form": form, "heading": "Register a vehicle"},
    )


@customer_required
def vehicle_edit(request, pk):
    # The owner filter doubles as the privacy guard and the 404 lookup.
    vehicle = get_object_or_404(
        Vehicle, pk=pk, owner=request.user.customer_profile
    )
    form = VehicleForm(request.POST or None, instance=vehicle)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Vehicle {vehicle} updated.")
        return redirect("vehicles:list")
    return render(
        request,
        "vehicles/form.html",
        {"form": form, "heading": f"Edit vehicle {vehicle.plate_number}"},
    )
