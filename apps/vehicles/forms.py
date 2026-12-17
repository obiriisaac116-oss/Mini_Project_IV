"""Vehicle self-service form for customers."""

from django import forms

from .models import Vehicle


class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = ("plate_number", "make", "model", "year", "colour")

    def clean_plate_number(self):
        """Normalise plates so the unique constraint cannot be bypassed
        by lower-case or padded duplicates."""
        plate = self.cleaned_data["plate_number"].strip().upper()
        if not plate:
            raise forms.ValidationError("Enter the vehicle's plate number.")
        return plate
