"""Forms for preparing quotations (mechanic) and reviewing them (admin)."""

from django import forms

from apps.inventory.models import SparePart


class QuotationDetailsForm(forms.Form):
    labour_cost = forms.DecimalField(
        label="Labour cost", min_value=0, max_digits=10, decimal_places=2,
    )
    notes = forms.CharField(
        label="Notes for the customer (optional)", required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )


class QuotationItemForm(forms.Form):
    spare_part = forms.ModelChoiceField(
        queryset=SparePart.objects.all(),
        required=False, empty_label="Select a spare part",
        label="Spare part",
    )
    quantity = forms.IntegerField(
        required=False, min_value=1, label="Quantity",
    )

    def clean(self):
        cleaned = super().clean()
        part = cleaned.get("spare_part")
        quantity = cleaned.get("quantity")
        if part and quantity is None:
            self.add_error("quantity", "Enter a quantity for the chosen part.")
        if part is None and quantity:
            self.add_error("spare_part", "Choose a part for this quantity.")
        return cleaned
