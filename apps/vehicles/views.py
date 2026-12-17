"""Customer vehicle management views.

Access rules enforced here:
- Only authenticated users with the Customers role reach these views.
- Every query is scoped to request.user.customer_profile, so a customer
  can never list or edit another customer's vehicle.
"""

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.decorators import customer_required

from .forms import VehicleForm
from .models import Vehicle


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
