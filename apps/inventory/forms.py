"""Mechanic form for recording spare parts consumed on a job."""

from django import forms

from .models import SparePart


class PartUsedForm(forms.Form):
    spare_part = forms.ModelChoiceField(
        queryset=SparePart.objects.all(),
        empty_label="Select a spare part", label="Spare part",
    )
    quantity = forms.IntegerField(min_value=1, label="Quantity")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["spare_part"].label_from_instance = (
            lambda obj: (f"{obj.name} ({obj.part_number}) - "
                         f"{obj.quantity_in_stock} in stock")
        )
