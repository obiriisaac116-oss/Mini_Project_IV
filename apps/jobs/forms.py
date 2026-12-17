"""Mechanic-facing forms for inspections and repair progress."""

from django import forms

from .models import JobCard


class InspectionForm(forms.ModelForm):
    """Records inspection findings and closes the inspection stage."""

    class Meta:
        model = JobCard
        fields = ("inspection_findings", "problems_identified",
                  "recommended_repairs", "labour_cost")
        widgets = {
            "inspection_findings": forms.Textarea(attrs={"rows": 3}),
            "problems_identified": forms.Textarea(attrs={"rows": 3}),
            "recommended_repairs": forms.Textarea(attrs={"rows": 3}),
        }


class RepairProgressForm(forms.Form):
    """Advances repair status with an explanatory description."""

    new_status = forms.ChoiceField(choices=(), label="New repair status")
    description = forms.CharField(
        label="Description of this update",
        widget=forms.Textarea(attrs={"rows": 2}),
    )
    repair_description = forms.CharField(
        label="Repair description so far (optional)",
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )
    labour_cost = forms.DecimalField(
        required=False, min_value=0, max_digits=10, decimal_places=2,
    )

    def __init__(self, job_card, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .services import TRANSITIONS

        choices = [
            (status, dict(JobCard.STATUS_CHOICES)[status])
            for status in TRANSITIONS.get(job_card.status, [])
        ]
        self.fields["new_status"].choices = choices
        self.initial["labour_cost"] = job_card.labour_cost
        self.initial["repair_description"] = job_card.repair_description
