"""Customer-facing appointment forms."""

from django import forms

from apps.services.models import Service

from . import slots
from .models import Appointment


class BookingStartForm(forms.Form):
    """Step 1 of booking: vehicle, service, date, notes."""

    vehicle = forms.ModelChoiceField(
        queryset=None, empty_label="Select a vehicle", label="Vehicle"
    )
    service = forms.ModelChoiceField(
        queryset=Service.objects.filter(is_active=True),
        empty_label="Select a service", label="Service",
    )
    appointment_date = forms.DateField(
        label="Preferred date",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    customer_notes = forms.CharField(
        label="Describe the problem (optional)",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    def __init__(self, customer, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["vehicle"].queryset = customer.vehicles.all()

    def clean_appointment_date(self):
        day = self.cleaned_data["appointment_date"]
        bookable, reason = slots.day_is_bookable(day)
        if not bookable:
            raise forms.ValidationError(reason)
        return day


class RescheduleStartForm(forms.Form):
    """Step 1 of rescheduling: new date and optional reason."""

    appointment_date = forms.DateField(
        label="New date",
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    reason = forms.CharField(
        label="Reason for rescheduling (optional)",
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    def clean_appointment_date(self):
        day = self.cleaned_data["appointment_date"]
        bookable, reason = slots.day_is_bookable(day)
        if not bookable:
            raise forms.ValidationError(reason)
        return day


def validate_slot(day, slot_time, exclude_appointment_pk=None):
    """Confirm a submitted slot is still on the available grid."""
    try:
        available = slots.available_slots(day, exclude_appointment_pk)
    except Exception:
        return False
    return slot_time in available


def slot_from_time_string(value):
    """Convert the submitted 'HH:MM' slot value back to a time object."""
    try:
        hour, minute = value.split(":")
        return slots.time(int(hour), int(minute))
    except (AttributeError, ValueError):
        return None
