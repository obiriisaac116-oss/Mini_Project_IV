"""Customer appointment booking, cancellation and rescheduling views.

Every booking write runs inside a database transaction. The partial
unique constraint in the Appointment model is the final guard: if two
customers submit the same slot at the same moment, one INSERT fails
with IntegrityError and that customer is sent back to pick another
slot instead of a double booking being created.
"""

from datetime import date, datetime

from django.contrib import messages
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.decorators import customer_required
from apps.services.models import Service
from apps.vehicles.models import Vehicle

from . import slots
from .forms import (BookingStartForm, RescheduleStartForm, slot_from_time_string,
                    validate_slot)
from .models import Appointment, AppointmentHistory


def _parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def _customer_appointments(user):
    return Appointment.objects.filter(
        vehicle__owner=user.customer_profile
    ).select_related("vehicle", "service")


@customer_required
def appointment_list(request):
    today = date.today()
    upcoming = _customer_appointments(user=request.user).filter(
        appointment_date__gte=today,
        status__in=Appointment.HOLDING_STATUSES,
    )
    previous = _customer_appointments(user=request.user).exclude(
        pk__in=upcoming.values("pk")
    )
    return render(request, "scheduling/list.html", {
        "upcoming": upcoming,
        "previous": previous,
    })


@customer_required
def booking_start(request):
    customer = request.user.customer_profile
    if not customer.vehicles.exists():
        messages.info(
            request, "Register a vehicle first, then book its appointment."
        )
        return redirect("vehicles:create")

    form = BookingStartForm(customer, request.POST or None)
    if request.method == "POST" and form.is_valid():
        day = form.cleaned_data["appointment_date"]
        available = slots.available_slots(day)
        if not available:
            messages.warning(
                request,
                "No free slots remain on that date. Choose another date.",
            )
        else:
            slot_choices = [(t.strftime("%H:%M"), slots.slot_label(t))
                            for t in available]
            return render(request, "scheduling/slots.html", {
                "heading": "Confirm your appointment",
                "date": day,
                "slot_choices": slot_choices,
                "post_url": "scheduling:booking_confirm",
                "back_url": "scheduling:booking_start",
                "hidden_fields": [
                    ("vehicle", form.cleaned_data["vehicle"].pk),
                    ("service", form.cleaned_data["service"].pk),
                    ("appointment_date", day.isoformat()),
                    ("customer_notes", form.cleaned_data["customer_notes"]),
                ],
            })
    return render(request, "scheduling/book.html", {"form": form})


@customer_required
def booking_confirm(request):
    if request.method != "POST":
        return redirect("scheduling:booking_start")
    customer = request.user.customer_profile

    vehicle = get_object_or_404(
        Vehicle, pk=request.POST.get("vehicle"), owner=customer
    )
    service = get_object_or_404(
        Service, pk=request.POST.get("service"), is_active=True
    )
    day = _parse_date(request.POST.get("appointment_date"))
    if day is None:
        messages.error(request, "The submitted date was invalid.")
        return redirect("scheduling:booking_start")

    slot_time = slot_from_time_string(request.POST.get("slot"))
    if slot_time is None or not validate_slot(day, slot_time):
        messages.error(request, "That slot is no longer available.")
        return redirect("scheduling:booking_start")

    try:
        with transaction.atomic():
            appointment = Appointment.objects.create(
                vehicle=vehicle,
                service=service,
                appointment_date=day,
                start_time=slot_time,
                customer_notes=request.POST.get("customer_notes", ""),
                status=Appointment.STATUS_PENDING,
            )
            AppointmentHistory.objects.create(
                appointment=appointment,
                action="created",
                new_status=Appointment.STATUS_PENDING,
                new_date=day,
                new_start=slot_time,
                changed_by=request.user,
                reason="Customer booked online.",
            )
    except IntegrityError:
        messages.error(
            request,
            "Another customer just reserved that slot. Please choose a different slot.",
        )
        return redirect("scheduling:booking_start")

    messages.success(
        request,
        f"Appointment requested for {vehicle} on {day} at "
        f"{slot_time.strftime('%H:%M')}. Status: pending workshop approval.",
    )
    return redirect("scheduling:list")


@customer_required
def appointment_cancel(request, pk):
    appointment = get_object_or_404(
        Appointment, pk=pk, vehicle__owner=request.user.customer_profile
    )
    if request.method == "POST":
        if appointment.status != Appointment.STATUS_PENDING:
            messages.warning(
                request,
                "Only pending appointments can be cancelled online; "
                "contact the workshop to change an approved appointment.",
            )
        else:
            appointment.status = Appointment.STATUS_CANCELLED
            appointment.save(update_fields=["status", "updated_at"])
            AppointmentHistory.objects.create(
                appointment=appointment,
                action="cancelled",
                previous_status=Appointment.STATUS_PENDING,
                new_status=Appointment.STATUS_CANCELLED,
                reason=request.POST.get("reason", ""),
                changed_by=request.user,
            )
            messages.success(request, "Appointment cancelled.")
    return redirect("scheduling:list")


@customer_required
def reschedule_start(request, pk):
    appointment = get_object_or_404(
        Appointment, pk=pk, vehicle__owner=request.user.customer_profile
    )
    if appointment.status != Appointment.STATUS_PENDING:
        messages.warning(
            request,
            "Only pending appointments can be rescheduled online; "
            "approved appointments are rescheduled by the workshop.",
        )
        return redirect("scheduling:list")

    form = RescheduleStartForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        day = form.cleaned_data["appointment_date"]
        available = slots.available_slots(day, exclude_appointment_pk=appointment.pk)
        if not available:
            messages.warning(
                request, "No free slots on that date. Choose another date."
            )
        else:
            slot_choices = [(t.strftime("%H:%M"), slots.slot_label(t))
                            for t in available]
            return render(request, "scheduling/slots.html", {
                "heading": "Confirm the new appointment time",
                "date": day,
                "slot_choices": slot_choices,
                "post_url": "scheduling:reschedule_confirm",
                "back_url": "scheduling:reschedule_start",
                "back_url_pk": appointment.pk,
                "hidden_fields": [
                    ("appointment", appointment.pk),
                    ("appointment_date", day.isoformat()),
                    ("reason", form.cleaned_data["reason"]),
                ],
            })
    return render(request, "scheduling/reschedule.html", {
        "form": form, "appointment": appointment,
    })


@customer_required
def reschedule_confirm(request):
    if request.method != "POST":
        return redirect("scheduling:list")
    appointment = get_object_or_404(
        Appointment, pk=request.POST.get("appointment"),
        vehicle__owner=request.user.customer_profile,
    )
    if appointment.status != Appointment.STATUS_PENDING:
        messages.warning(request, "This appointment can no longer be rescheduled online.")
        return redirect("scheduling:list")

    day = _parse_date(request.POST.get("appointment_date"))
    if day is None:
        messages.error(request, "The submitted date was invalid.")
        return redirect("scheduling:reschedule_start", appointment.pk)

    slot_time = slot_from_time_string(request.POST.get("slot"))
    if slot_time is None or not validate_slot(
            day, slot_time, exclude_appointment_pk=appointment.pk):
        messages.error(request, "That slot is no longer available.")
        return redirect("scheduling:reschedule_start", appointment.pk)

    previous_date, previous_start = (
        appointment.appointment_date, appointment.start_time
    )
    try:
        with transaction.atomic():
            appointment.appointment_date = day
            appointment.start_time = slot_time
            appointment.save(update_fields=[
                "appointment_date", "start_time", "updated_at",
            ])
            AppointmentHistory.objects.create(
                appointment=appointment,
                action="rescheduled",
                previous_date=previous_date,
                new_date=day,
                previous_start=previous_start,
                new_start=slot_time,
                reason=request.POST.get("reason", ""),
                changed_by=request.user,
            )
    except IntegrityError:
        messages.error(
            request,
            "Another customer just reserved that slot. Please choose a different slot.",
        )
        return redirect("scheduling:reschedule_start", appointment.pk)

    messages.success(request, "Appointment rescheduled.")
    return redirect("scheduling:list")
